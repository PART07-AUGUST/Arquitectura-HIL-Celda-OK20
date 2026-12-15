"""Script de validacion y descubrimiento OPC UA para Capa 3 (Siemens S7-1200, HIL-07).

Ejecuta por etapas las pruebas P01 a P13 contra el PLC fisico sin asumir namespaces
(ns=3 ni ns=4): explora el arbol real del servidor OPC UA, identifica la Server
Interface OK20_Interface y las variables contractuales, ejecuta lecturas/escrituras
controladas (solo con --ejecutar-escrituras) y restaura siempre las condiciones
nominales al finalizar.

Uso:
  1) Solo lectura y descubrimiento (P01-P04, P12-P13 si hay diagnostico):
     python capa3_plc_tia/validar_plc_opcua.py --endpoint opc.tcp://192.168.0.1:4840

  2) Bateria completa con escrituras controladas (detener edge_bridge antes):
     python capa3_plc_tia/validar_plc_opcua.py --endpoint opc.tcp://192.168.0.1:4840 --ejecutar-escrituras
"""

from __future__ import annotations

import argparse
import asyncio
from datetime import datetime, timezone
import json
from pathlib import Path
import socket
import time
from typing import Any
from urllib.parse import urlparse

from asyncua import Client, ua

CONTRACT_VARS = {
    "PV_Altura_Espuma": {"expected_writable": True, "nominal": 250.0},
    "SP_Altura_Espuma": {"expected_writable": False, "nominal": 250.0},
    "MV_Valvula_Dardo": {"expected_writable": False, "nominal": 52.0},
    "Perturbacion_Qin": {"expected_writable": True, "nominal": 150.0},
    "Flujo_Aire_Qair": {"expected_writable": True, "nominal": 6.5},
}

OPTIONAL_DIAG_VARS = (
    "Diag_Ciclos_OB30",
    "PID_Modo_Actual",
    "PID_Error_Activo",
    "PID_Error_Codigo",
    "Diag_Estado_OK",
)


def check_tcp(host: str, port: int, timeout: float = 3.0) -> tuple[bool, str]:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True, f"Puerto TCP {host}:{port} accesible"
    except Exception as exc:
        return False, f"Error de conectividad TCP a {host}:{port}: {exc!r}"


def decode_access_level(mask: int | None) -> str:
    if mask is None:
        return "DESCONOCIDO"
    can_read = bool(mask & 0x01)
    can_write = bool(mask & 0x02)
    if can_read and can_write:
        return "RD/WR"
    if can_read:
        return "RD"
    if can_write:
        return "WR"
    return "NONE"


async def discover_nodes(
    node: Any,
    path_prefix: str = "",
    depth: int = 0,
    max_depth: int = 6,
    visited: set[str] | None = None,
) -> list[dict[str, Any]]:
    if visited is None:
        visited = set()
    nid_str = node.nodeid.to_string()
    if nid_str in visited or depth > max_depth:
        return []
    visited.add(nid_str)

    found: list[dict[str, Any]] = []
    try:
        children = await node.get_children()
    except Exception:
        return found

    for child in children:
        c_nid = child.nodeid.to_string()
        try:
            bname_obj = await child.read_browse_name()
            bname = bname_obj.Name
            bname_full = bname_obj.to_string()
        except Exception:
            bname = "?"
            bname_full = "?"
        try:
            dname = (await child.read_display_name()).Text
        except Exception:
            dname = "?"
        try:
            nclass = (await child.read_node_class()).name
        except Exception:
            nclass = "?"

        # Omitir arbol masivo estandar de Server (i=2253)
        if c_nid == "i=2253" or bname_full in ("0:Server", "0:Types", "0:Views"):
            continue

        cur_path = f"{path_prefix}/{bname}" if path_prefix else bname
        info: dict[str, Any] = {
            "path": cur_path,
            "browse_name": bname,
            "browse_name_full": bname_full,
            "display_name": dname,
            "nodeid": c_nid,
            "namespace_index": child.nodeid.NamespaceIndex,
            "node_class": nclass,
        }

        if nclass == "Variable":
            try:
                dtype = await child.read_data_type()
                info["data_type"] = dtype.to_string()
            except Exception:
                info["data_type"] = None
            try:
                acc = await child.read_attribute(ua.AttributeIds.AccessLevel)
                info["access_level_mask"] = int(acc.Value.Value)
                info["access_level"] = decode_access_level(info["access_level_mask"])
            except Exception:
                info["access_level_mask"] = None
                info["access_level"] = "DESCONOCIDO"
            try:
                uacc = await child.read_attribute(ua.AttributeIds.UserAccessLevel)
                info["user_access_level_mask"] = int(uacc.Value.Value)
                info["user_access_level"] = decode_access_level(info["user_access_level_mask"])
            except Exception:
                info["user_access_level_mask"] = None
                info["user_access_level"] = "DESCONOCIDO"

        found.append(info)
        if depth < max_depth:
            found.extend(
                await discover_nodes(
                    child,
                    path_prefix=cur_path,
                    depth=depth + 1,
                    max_depth=max_depth,
                    visited=visited,
                )
            )
    return found


def pick_best_node(nodes: list[dict[str, Any]], var_name: str) -> dict[str, Any] | None:
    candidates = [
        n
        for n in nodes
        if n.get("node_class") == "Variable"
        and (n.get("browse_name") == var_name or n.get("display_name") == var_name)
    ]
    if not candidates:
        return None
    # Priorizar los nodos ubicados dentro de OK20_Interface
    for cand in candidates:
        if "OK20_Interface" in cand.get("path", ""):
            return cand
    return candidates[0]


async def write_float(client: Client, nodeid: str, value: float) -> None:
    node = client.get_node(nodeid)
    await node.write_value(ua.Variant(float(value), ua.VariantType.Float))


async def read_float(client: Client, nodeid: str) -> float:
    node = client.get_node(nodeid)
    val = await node.read_value()
    return float(val)


async def run_validation(
    endpoint: str,
    allow_writes: bool,
    wait_pid_seconds: float,
    output_path: Path | None,
) -> dict[str, Any]:
    parsed = urlparse(endpoint)
    host = parsed.hostname or "192.168.0.1"
    port = parsed.port or 4840

    tests: dict[str, dict[str, Any]] = {
        f"P{i:02d}": {"status": "PENDIENTE", "detail": "No ejecutada"}
        for i in range(1, 14)
    }
    report: dict[str, Any] = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "endpoint": endpoint,
        "allow_writes": allow_writes,
        "namespaces": [],
        "server_info": {},
        "discovered_contract_nodes": {},
        "discovered_diag_nodes": {},
        "tests": tests,
    }

    # --- P01: Conectividad TCP 4840 ---
    tcp_ok, tcp_msg = check_tcp(host, port)
    tests["P01"] = {"status": "PASS" if tcp_ok else "FAIL", "detail": tcp_msg}
    if not tcp_ok:
        return report

    client = Client(url=endpoint, timeout=5.0)
    wrote_any = False
    pv_nid: str | None = None
    qin_nid: str | None = None
    qair_nid: str | None = None

    try:
        # --- P02: Sesion OPC UA ---
        await client.connect()
        namespaces = await client.get_namespace_array()
        report["namespaces"] = namespaces
        tests["P02"] = {
            "status": "PASS",
            "detail": f"Sesion OPC UA abierta; {len(namespaces)} namespaces detectados",
        }

        # Metadatos del servidor (para P13 y auditoria)
        for label, nid in [
            ("ServerState", "i=2259"),
            ("ProductName", "i=2261"),
            ("ProductUri", "i=2262"),
            ("ManufacturerName", "i=2263"),
            ("SoftwareVersion", "i=2264"),
            ("BuildNumber", "i=2265"),
        ]:
            try:
                report["server_info"][label] = str(await client.get_node(nid).read_value())
            except Exception as exc:
                report["server_info"][label] = f"error: {exc!r}"

        # --- P03: Exploracion real de variables del proyecto ---
        all_nodes = await discover_nodes(client.nodes.objects, max_depth=6)
        missing_vars: list[str] = []
        permission_warnings: list[str] = []

        for var_name, meta in CONTRACT_VARS.items():
            matched = pick_best_node(all_nodes, var_name)
            if matched is None:
                missing_vars.append(var_name)
            else:
                report["discovered_contract_nodes"][var_name] = matched
                expected_perm = "RD/WR" if meta["expected_writable"] else "RD"
                actual_perm = matched.get("user_access_level", "DESCONOCIDO")
                if actual_perm != expected_perm:
                    permission_warnings.append(
                        f"{var_name}: esperado {expected_perm}, actual {actual_perm}"
                    )

        for diag_name in OPTIONAL_DIAG_VARS:
            matched = pick_best_node(all_nodes, diag_name)
            if matched is not None:
                report["discovered_diag_nodes"][diag_name] = matched

        if not missing_vars:
            detail = f"5/5 variables descubiertas. Advertencias de permisos: {permission_warnings or 'ninguna'}"
            tests["P03"] = {"status": "PASS", "detail": detail}
        else:
            tests["P03"] = {
                "status": "FAIL",
                "detail": f"Variables faltantes en servidor OPC UA: {missing_vars}. Revisar OK20_Interface.",
            }
            # Aun asi evaluamos P13 de diagnostico basico del servidor
            tests["P13"] = {
                "status": "FAIL",
                "detail": f"ServerState={report['server_info'].get('ServerState')}; faltan nodos del proyecto.",
            }
            return report

        mv_nid = report["discovered_contract_nodes"]["MV_Valvula_Dardo"]["nodeid"]
        pv_nid = report["discovered_contract_nodes"]["PV_Altura_Espuma"]["nodeid"]
        sp_nid = report["discovered_contract_nodes"]["SP_Altura_Espuma"]["nodeid"]
        qin_nid = report["discovered_contract_nodes"]["Perturbacion_Qin"]["nodeid"]
        qair_nid = report["discovered_contract_nodes"]["Flujo_Aire_Qair"]["nodeid"]

        # --- P04: Lectura de MV (y valores iniciales) ---
        mv_val = await read_float(client, mv_nid)
        sp_val = await read_float(client, sp_nid)
        pv_val = await read_float(client, pv_nid)
        qin_val = await read_float(client, qin_nid)
        qair_val = await read_float(client, qair_nid)
        tests["P04"] = {
            "status": "PASS" if (0.0 <= mv_val <= 100.0) else "FAIL",
            "detail": (
                f"MV={mv_val:.2f}% | SP={sp_val:.2f} mm | PV={pv_val:.2f} mm | "
                f"Qin={qin_val:.2f} m3/h | Qair={qair_val:.2f} Nm3/min"
            ),
        }

        # --- P12: Periodo de ejecucion OB30 (si Diag_Ciclos_OB30 esta expuesto) ---
        if "Diag_Ciclos_OB30" in report["discovered_diag_nodes"]:
            cyc_nid = report["discovered_diag_nodes"]["Diag_Ciclos_OB30"]["nodeid"]
            c0 = int(await client.get_node(cyc_nid).read_value())
            t0 = time.monotonic()
            await asyncio.sleep(5.0)
            c1 = int(await client.get_node(cyc_nid).read_value())
            dt = time.monotonic() - t0
            dc = c1 - c0
            if dc > 0:
                ts_ms = (dt / dc) * 1000.0
                p12_ok = 450.0 <= ts_ms <= 550.0
                tests["P12"] = {
                    "status": "PASS" if p12_ok else "FAIL",
                    "detail": f"Delta ciclos={dc} en {dt:.2f} s -> Ts medido={ts_ms:.1f} ms (objetivo 500 ms)",
                }
            else:
                tests["P12"] = {
                    "status": "FAIL",
                    "detail": f"Diag_Ciclos_OB30 no incremento ({c0} -> {c1}). Verificar OB30 en RUN.",
                }
        else:
            tests["P12"] = {
                "status": "PENDIENTE",
                "detail": "Diag_Ciclos_OB30 no expuesto en OK20_Interface; validar periodo 500 ms en Watch Table.",
            }

        # --- P13: Diagnostico de licencias y errores ---
        server_state = report["server_info"].get("ServerState", "")
        pid_err_detail = ""
        pid_has_error = False
        if "PID_Error_Activo" in report["discovered_diag_nodes"]:
            err_flag = bool(
                await client.get_node(
                    report["discovered_diag_nodes"]["PID_Error_Activo"]["nodeid"]
                ).read_value()
            )
            pid_has_error = err_flag
            pid_err_detail += f" | PID_Error_Activo={err_flag}"
        if "PID_Error_Codigo" in report["discovered_diag_nodes"]:
            err_code = await client.get_node(
                report["discovered_diag_nodes"]["PID_Error_Codigo"]["nodeid"]
            ).read_value()
            pid_err_detail += f" | PID_Error_Codigo={err_code}"
            if int(err_code) != 0:
                pid_has_error = True
        if "PID_Modo_Actual" in report["discovered_diag_nodes"]:
            pid_mode = await client.get_node(
                report["discovered_diag_nodes"]["PID_Modo_Actual"]["nodeid"]
            ).read_value()
            pid_err_detail += f" | PID_Modo_Actual={pid_mode}"

        p13_ok = (server_state == "0") and (not pid_has_error)
        tests["P13"] = {
            "status": "PASS" if p13_ok else "FAIL",
            "detail": (
                f"ServerState={server_state} (0=Running), FW/SW={report['server_info'].get('SoftwareVersion')}"
                f"{pid_err_detail}. Confirmar tambien Diagnostics Buffer en TIA Portal."
            ),
        }

        if not allow_writes:
            for code in ("P05", "P06", "P07", "P08", "P09", "P10", "P11"):
                tests[code] = {
                    "status": "PENDIENTE",
                    "detail": "Ejecutar con --ejecutar-escrituras (con edge_bridge detenido)",
                }
            return report

        wrote_any = True

        # --- P05: Escritura controlada de PV ---
        await write_float(client, pv_nid, 248.5)
        pv_rb = await read_float(client, pv_nid)
        tests["P05"] = {
            "status": "PASS" if abs(pv_rb - 248.5) < 0.05 else "FAIL",
            "detail": f"Escrito PV=248.5 mm, leido PV={pv_rb:.2f} mm",
        }

        # --- P06: Escritura de Qin ---
        await write_float(client, qin_nid, 162.5)
        qin_rb = await read_float(client, qin_nid)
        tests["P06"] = {
            "status": "PASS" if abs(qin_rb - 162.5) < 0.05 else "FAIL",
            "detail": f"Escrito Qin=162.5 m3/h, leido Qin={qin_rb:.2f} m3/h",
        }

        # --- P07: Escritura de Qair ---
        await write_float(client, qair_nid, 7.1)
        qair_rb = await read_float(client, qair_nid)
        tests["P07"] = {
            "status": "PASS" if abs(qair_rb - 7.1) < 0.05 else "FAIL",
            "detail": f"Escrito Qair=7.1 Nm3/min, leido Qair={qair_rb:.2f} Nm3/min",
        }

        # --- P08: Validacion mediante Watch Table (requiere verificacion visual en TIA Portal) ---
        tests["P08"] = {
            "status": "PENDIENTE",
            "detail": (
                "Confirmar visualmente en WT_Flotacion_OK20 de TIA Portal los valores "
                "escritos (PV/Qin/Qair) y adjuntar captura de pantalla."
            ),
        }

        # Estabilizar en PV = SP antes de P09
        await write_float(client, pv_nid, sp_val)
        await asyncio.sleep(wait_pid_seconds)
        mv_base_p09 = await read_float(client, mv_nid)

        # --- P09: Respuesta ante PV < SP (debe AUMENTAR MV) ---
        pv_low = max(0.0, sp_val - 12.0)
        await write_float(client, pv_nid, pv_low)
        await asyncio.sleep(wait_pid_seconds)
        mv_after_low = await read_float(client, mv_nid)
        p09_ok = mv_after_low > mv_base_p09
        tests["P09"] = {
            "status": "PASS" if p09_ok else "FAIL",
            "detail": (
                f"SP={sp_val:.1f} mm, PV={pv_low:.1f} mm (PV<SP): "
                f"MV paso de {mv_base_p09:.2f}% a {mv_after_low:.2f}% (esperado: aumento)"
            ),
        }

        # --- P10: Respuesta ante PV > SP (debe DISMINUIR MV) ---
        mv_base_p10 = mv_after_low
        pv_high = min(500.0, sp_val + 15.0)
        await write_float(client, pv_nid, pv_high)
        await asyncio.sleep(wait_pid_seconds)
        mv_after_high = await read_float(client, mv_nid)
        p10_ok = mv_after_high < mv_base_p10
        tests["P10"] = {
            "status": "PASS" if p10_ok else "FAIL",
            "detail": (
                f"SP={sp_val:.1f} mm, PV={pv_high:.1f} mm (PV>SP): "
                f"MV paso de {mv_base_p10:.2f}% a {mv_after_high:.2f}% (esperado: disminucion)"
            ),
        }

        # --- P11: Verificacion de limites 0-100 % ---
        await write_float(client, pv_nid, 120.0)
        await asyncio.sleep(wait_pid_seconds * 1.5)
        mv_sat_high = await read_float(client, mv_nid)

        await write_float(client, pv_nid, 380.0)
        await asyncio.sleep(wait_pid_seconds * 1.5)
        mv_sat_low = await read_float(client, mv_nid)

        p11_ok = (0.0 <= mv_sat_high <= 100.0) and (0.0 <= mv_sat_low <= 100.0) and (mv_sat_high > mv_sat_low)
        tests["P11"] = {
            "status": "PASS" if p11_ok else "FAIL",
            "detail": (
                f"PV=120 mm -> MV={mv_sat_high:.2f}% (tope <=100%); "
                f"PV=380 mm -> MV={mv_sat_low:.2f}% (piso >=0%)"
            ),
        }

    except Exception as exc:
        if tests["P02"]["status"] == "PENDIENTE":
            tests["P02"] = {"status": "FAIL", "detail": f"Error al abrir sesion OPC UA: {exc!r}"}
        else:
            report["unexpected_error"] = repr(exc)
    finally:
        # Restaurar siempre condiciones nominales si se realizo alguna escritura
        if wrote_any and pv_nid and qin_nid and qair_nid:
            try:
                await write_float(client, pv_nid, 250.0)
                await write_float(client, qin_nid, 150.0)
                await write_float(client, qair_nid, 6.5)
                report["nominal_restored"] = True
            except Exception as exc:
                report["nominal_restored"] = False
                report["nominal_restore_error"] = repr(exc)
        try:
            await client.disconnect()
        except Exception:
            pass

    if output_path is not None:
        output_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    return report


def print_summary(report: dict[str, Any]) -> None:
    print("\n=== RESUMEN DE VALIDACION HIL-07 (CAPA 3 OPC UA) ===")
    print(f"Endpoint : {report['endpoint']}")
    print(f"Timestamp: {report['timestamp_utc']}")
    print(f"Namespaces: {report['namespaces']}")
    print("\n--- Pruebas P01-P13 ---")
    for code in sorted(report["tests"].keys()):
        item = report["tests"][code]
        print(f"  {code}: [{item['status']:9s}] {item['detail']}")

    contract = report.get("discovered_contract_nodes", {})
    if contract:
        print("\n--- NodeIds reales descubiertos ---")
        for name, info in contract.items():
            print(
                f"  {name:18s} -> {info['nodeid']} "
                f"(permiso={info.get('user_access_level')}, ruta={info.get('path')})"
            )
        if all(k in contract for k in ("MV_Valvula_Dardo", "PV_Altura_Espuma", "Perturbacion_Qin", "Flujo_Aire_Qair")):
            print("\n--- Bloque listo para edge_bridge/.env ---")
            print(f"PLC_OPCUA_ENDPOINT={report['endpoint']}")
            print(f"NODE_ID_MV={contract['MV_Valvula_Dardo']['nodeid']}")
            print(f"NODE_ID_PV={contract['PV_Altura_Espuma']['nodeid']}")
            print(f"NODE_ID_QIN={contract['Perturbacion_Qin']['nodeid']}")
            print(f"NODE_ID_QAIR={contract['Flujo_Aire_Qair']['nodeid']}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Validacion OPC UA P01-P13 para Capa 3 S7-1200 (HIL-07).")
    parser.add_argument(
        "--endpoint",
        default="opc.tcp://192.168.0.1:4840",
        help="Endpoint OPC UA del PLC S7-1200 (por defecto opc.tcp://192.168.0.1:4840)",
    )
    parser.add_argument(
        "--ejecutar-escrituras",
        action="store_true",
        help="Habilita P05-P11 con escrituras controladas (detener edge_bridge antes de usar).",
    )
    parser.add_argument(
        "--espera-pid",
        type=float,
        default=2.5,
        help="Segundos de espera entre escalones PV para observar respuesta del PID (default 2.5 s).",
    )
    parser.add_argument(
        "--guardar-json",
        type=Path,
        default=None,
        help="Ruta opcional para guardar evidencia JSON (no subir datos privados a git).",
    )
    args = parser.parse_args()

    report = asyncio.run(
        run_validation(
            endpoint=args.endpoint,
            allow_writes=args.ejecutar_escrituras,
            wait_pid_seconds=args.espera_pid,
            output_path=args.guardar_json,
        )
    )
    print_summary(report)


if __name__ == "__main__":
    main()
