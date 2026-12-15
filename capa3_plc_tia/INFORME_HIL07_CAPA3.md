# Informe Técnico HIL-07 — Auditoría, Diseño de Capa 3 y Estado de Pruebas

**Proyecto:** Arquitectura Hardware-in-the-Loop (HIL) — Celda de Flotación Rougher Outokumpu OK-20  
**Repositorio:** `https://github.com/PART07-AUGUST/Arquitectura-HIL-Celda-OK20`  
**Rama / Commit auditado:** `main` / `9c8f36b2e0c3662ae9ae45035e9036aa6b7ada74`  
**Controlador objetivo:** Siemens S7-1200 CPU 1214C DC/DC/Rly (FW online reportado V4.7, IP `192.168.0.1`, TIA Portal V17)

---

## 1. Auditoría inicial ejecutada (hechos verificados)

1. **Estado de Git:**
   - Se ejecutó `git fetch origin` preservando el árbol de trabajo (sin cambios no confirmados previos).
   - Rama activa: `main`, sincronizada con `origin/main` en el commit `9c8f36b`.
   - Capas existentes verificadas sin modificaciones: `capa1_gemelo/`, `capa2_nodered/`, `edge_bridge/`.
2. **Proyecto TIA Portal existente en este equipo:**
   - Se verificó la ruta estándar de instalación `C:\Program Files\Siemens\Automation\Portal V17` (`False`) y se buscaron archivos `.ap17`, `.zap17` y `.scl` en el repositorio y directorios de usuario (`Documents`, `Downloads`, `Desktop`, `OneDrive`, `Pictures`): **no existe actualmente un archivo `.ap17`/`.zap17` local en este host**.
   - Por tanto, la copia de seguridad `.zap17` del proyecto existente y la inspección de bloques previos en TIA Portal V17 deben realizarse en la estación/VM donde reside TIA Portal V17 (instrucciones incluidas en `README_TIA_V17.md`).
3. **Conectividad actual con el PLC físico (`192.168.0.1:4840`):**
   - Verificación `ipconfig`: el adaptador Ethernet local reportó `medios desconectados` y el equipo se encontraba únicamente en Wi-Fi (`192.168.254.253/24`).
   - Prueba TCP real contra `192.168.0.1:4840`: `TimeoutError('timed out')`.
   - En cumplimiento estricto de la regla **"No inventar resultados de compilación, pruebas ni NodeIds"**, ninguna prueba contra hardware físico se marca como `PASS`; todas las evidencias dependientes de TIA Portal y del PLC físico quedan registradas transparentemente como `PENDIENTE` (y `P01` como `FAIL` en este host desconectado) hasta ejecutar `validar_plc_opcua.py` en la red del laboratorio.

---

## 2. Justificación técnica de diseño (material para exposición final)

### 2.1 Causa raíz de `BadNodeIdUnknown` en Siemens S7-1200
- El cliente `edge_bridge` tenía configurados por defecto NodeIds estilo S7-1500: `ns=3;s="DB_Flotacion_OK20"."MV_Valvula_Dardo"`.
- A diferencia de S7-1500, la familia **S7-1200 (FW V4.4–V4.7)** **no dispone de la *Standard SIMATIC Server Interface*** que publica automáticamente todos los bloques DB en `ns=3`.
- En S7-1200, el servidor OPC UA integrado responde al puerto `4840`, abre sesión y permite navegar los nodos estándar de diagnóstico (`ns=0`), pero devuelve **`BadNodeIdUnknown`** ante cualquier variable de usuario hasta que se crea, compila y descarga una **Server Interface** explícita (`OK20_Interface`) mapeando las variables de `DB_Flotacion_OK20`.
- Los NodeIds reales dependerán de la definición de `OK20_Interface` (frecuentemente en `ns=4`), por lo cual **no se asumen namespaces** y se descubren automáticamente con `validar_plc_opcua.py`.

### 2.2 Bloque de datos `DB_Flotacion_OK20` y acceso optimizado
- Se mantienen exactamente los 5 nombres y tipos `REAL` del contrato HIL (`PV_Altura_Espuma`, `SP_Altura_Espuma`, `MV_Valvula_Dardo`, `Perturbacion_Qin`, `Flujo_Aire_Qair`) con sus valores nominales (`250.0`, `250.0`, `52.0`, `150.0`, `6.5`).
- Se conserva **acceso optimizado (`S7_Optimized_Access := 'TRUE'`)** porque el servidor OPC UA del S7-1200 opera de forma simbólica; desactivar la optimización o habilitar `PUT/GET` no aporta beneficio y degradaría seguridad y rendimiento de memoria en S7-1200.
- Se agregan únicamente variables auxiliares justificadas de diagnóstico (`Diag_Ciclos_OB30` para verificar los `500 ms` de `OB30` en P12, `Diag_MV_Saturada_*` para P11, `Diag_Error_SP_PV_mm` para P08–P10 y `PID_Error_*` / `PID_Modo_Actual` para P13).

### 2.3 Controlador principal `PID_Compact` y verificación del sentido de actuación
- El modelo hidrodinámico verificado en `capa1_gemelo/src/domain/ok20_process_model.py` y `level_sensor.py` establece:
  - Balance volumétrico: $\frac{dh_{pulpa}}{dt} = \frac{Q_{in} - Q_{out}(MV) - Q_{concentrado}}{A_{celda}}$, con $Q_{out}$ creciendo linealmente con la apertura $MV$ de la válvula dardo `LCV-101`.
  - Sensor virtual `LIT-101`: $PV = h_{espuma} = \left(H_{rebose} - (h_{pulpa} + \alpha \cdot Q_{air})\right) \cdot 1000\ [\text{mm}]$.
- **Consecuencia física clave:** abrir la válvula dardo ($MV \uparrow$) aumenta $Q_{out}$, hace descender $h_{pulpa}$ y **aumenta la altura de espuma $PV$** ($\frac{\partial PV}{\partial MV} > 0$).
- Por tanto, cuando $PV < SP$ (espuma demasiado delgada / pulpa muy alta), el error $e = SP - PV > 0$ debe **aumentar la apertura de la válvula dardo** por encima de `52.0 %`. En `PID_Compact` esto corresponde a **`InvertControlLogic = FALSE`** (lógica estándar directa sobre el error).
- Parámetros configurados en `OB30` (`500 ms` = `500000 us`): `Kp = 1.8`, `Ti = 25.0 s`, `Td = 2.0 s`, límites de salida `0.0–100.0 %`, entradas/salidas en ingeniería (`Input`/`Output` REAL, no `Input_PER`/`Output_PER`).
- **Verificación matemática fuera de línea** (simulando el algoritmo discreto equivalente de respaldo en lazo cerrado contra `Ok20ProcessModel` de Capa 1 durante `150 s` con `dt = 0.5 s` y perturbaciones sinusoidales + ruido gaussiano):
  - Inicialización *bumpless*: `MV(0) = 52.00 %` sin salto con `PV = SP = 250.0 mm`.
  - `PV < SP`: `MV` incrementa inmediatamente sobre `52.0 %`.
  - `PV > SP`: `MV` disminuye inmediatamente por debajo de `52.0 %`.
  - Saturación y anti-windup: salida estrictamente acotada en `[0.0, 100.0] %` e integrador congelado en saturación.
  - Estabilidad en lazo cerrado con Capa 1: `PV` regulada en el entorno de `250 mm` (`[236.0, 265.2] mm` bajo perturbación continua de `±18 m3/h` en `Q_in` y `±0.8 Nm3/min` en `Q_air`).

### 2.4 Bloque de respaldo `FB_PID_OK20_ALTERNATIVO` y exclusividad sobre `MV`
- Solo se utilizará si `PID_Compact` presentase incompatibilidad comprobada.
- Incluye interlock interno (`Enable := FALSE`, `PID_Compact_Activo := TRUE`), validación contra `NaN`/`Inf`, inicialización *bumpless* en `52.0 %`, derivada filtrada sobre `-PV` (evita *derivative kick*) y anti-windup por integración condicional (*clamping*).
- **Nunca** deben conectarse ambos controladores simultáneamente a `DB_Flotacion_OK20.MV_Valvula_Dardo`.

### 2.5 Compatibilidad TIA Portal V17 ↔ FW V4.7 y licenciamiento OPC UA
- En TIA Portal V17 el hardware se configura con CPU 1214C DC/DC/Rly **FW V4.5**, compatible de forma descendente con la CPU física **FW V4.7**.
- En *Runtime licenses -> OPC UA* se selecciona **`SIMATIC OPC UA S7-1200 Basic`** sin comprar licencias adicionales ni instalar software externo.

---

## 3. Tabla de NodeIds reales descubiertos

> **Estado actual:** `PENDIENTE` — completar automáticamente con la salida de `python capa3_plc_tia/validar_plc_opcua.py` cuando el PLC físico (`192.168.0.1`) tenga descargada `OK20_Interface`.

| Variable contractual | Bloque / Interfaz | Permiso esperado | NodeId real descubierto | Tipo OPC UA | Estado |
|---|---|---|---|---|---|
| `PV_Altura_Espuma` | `OK20_Interface` | `RD/WR` | `PENDIENTE_EXPLORACION_PLC` | `Float` | `PENDIENTE` |
| `SP_Altura_Espuma` | `OK20_Interface` | `RD` | `PENDIENTE_EXPLORACION_PLC` | `Float` | `PENDIENTE` |
| `MV_Valvula_Dardo` | `OK20_Interface` | `RD` | `PENDIENTE_EXPLORACION_PLC` | `Float` | `PENDIENTE` |
| `Perturbacion_Qin` | `OK20_Interface` | `RD/WR` | `PENDIENTE_EXPLORACION_PLC` | `Float` | `PENDIENTE` |
| `Flujo_Aire_Qair` | `OK20_Interface` | `RD/WR` | `PENDIENTE_EXPLORACION_PLC` | `Float` | `PENDIENTE` |

---

## 4. Informe de pruebas con el PLC físico (`P01–P13`)

| Código | Prueba | Estado actual | Evidencia / Observación real |
|---|---|---|---|
| **P01** | Conectividad TCP `192.168.0.1:4840` | **FAIL (host desconectado)** | En la auditoría desde este equipo, Ethernet figura `medios desconectados` y TCP 4840 retornó `TimeoutError`. Re-ejecutar en red del laboratorio. |
| **P02** | Establecimiento de sesión OPC UA | **PENDIENTE** | Requiere conectividad física con `192.168.0.1:4840`. |
| **P03** | Exploración de variables del proyecto (`OK20_Interface`) | **PENDIENTE** | Ejecutar tras importar SCL, crear `OK20_Interface` y descargar al PLC. |
| **P04** | Lectura de `MV_Valvula_Dardo` | **PENDIENTE** | Validar con `validar_plc_opcua.py`. |
| **P05** | Escritura controlada de `PV_Altura_Espuma` | **PENDIENTE** | Ejecutar con `--ejecutar-escrituras` y `edge_bridge` detenido. |
| **P06** | Escritura controlada de `Perturbacion_Qin` | **PENDIENTE** | Ejecutar con `--ejecutar-escrituras`. |
| **P07** | Escritura controlada de `Flujo_Aire_Qair` | **PENDIENTE** | Ejecutar con `--ejecutar-escrituras`. |
| **P08** | Validación mediante Watch Table (`WT_Flotacion_OK20`) | **PENDIENTE** | Capturar pantalla en TIA Portal V17 online. |
| **P09** | Respuesta del controlador ante `PV < SP` (`MV` aumenta) | **PENDIENTE** | Verificado matemáticamente en simulación; pendiente en PLC físico. |
| **P10** | Respuesta del controlador ante `PV > SP` (`MV` disminuye) | **PENDIENTE** | Verificado matemáticamente en simulación; pendiente en PLC físico. |
| **P11** | Verificación de límites `0–100 %` | **PENDIENTE** | Verificado matemáticamente en simulación; pendiente en PLC físico. |
| **P12** | Confirmación del periodo de ejecución de `OB30` (`500 ms`) | **PENDIENTE** | Medir con `Diag_Ciclos_OB30` (+2 ciclos/s) y Watch Table. |
| **P13** | Diagnóstico de licencias y errores | **PENDIENTE** | Revisar `ServerState`, `PID_Error_Activo`/`PID_Error_Codigo` y *Diagnostics Buffer* de TIA Portal. |

---

## 5. Lista de verificación de entregables (Sección 11) y criterio final (Sección 12)

- [x] Archivos SCL reales en ASCII puro (`01_DB_Flotacion_OK20.scl`, `02_FB_Diagnostico_OK20.scl`, `03_FB_PID_OK20_ALTERNATIVO.scl`).
- [x] Guía exacta de importación y configuración manual/automatizable (`README_TIA_V17.md`).
- [x] Tabla de variables (`TABLA_VARIABLES_OPCUA.csv`).
- [x] Script automatizado de descubrimiento de NodeIds y pruebas P01–P13 (`validar_plc_opcua.py`).
- [x] Informe técnico y matriz `PASS/FAIL/PENDIENTE` sin datos inventados (`INFORME_HIL07_CAPA3.md`).
- [ ] Tabla de NodeIds reales poblada desde el PLC físico (requiere descarga en TIA V17 y conexión a `192.168.0.1`).
- [ ] Evidencia real de compilación, descarga, Watch Table, `PID_Compact` activo y lecturas/escrituras OPC UA.
- [ ] Archivo `.zap17` real archivado desde TIA Portal V17 (si es posible en la estación del laboratorio).
- [ ] **Criterio final HIL:** el lazo HIL **NO se declara completado** hasta ejecutar exitosamente `P01–P13` en el PLC físico y validar el lazo cerrado conjunto con las Capas 1 y 2 desplegadas en Render (`POST https://capa2-nodered-ok20.onrender.com/api/plc/sync`).
