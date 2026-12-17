# Material Base para Informe Final — Arquitectura HIL Celda de Flotación Rougher Outokumpu OK-20

> **Propósito de este documento:** Contiene toda la información técnica real, arquitectura, ecuaciones, parámetros, NodeIds descubiertos, resultados de pruebas e incidencias resueltas del proyecto para redactar el informe final (Word / LaTeX / PDF) sin inventar ningún dato.

---

## 1. Datos Generales del Proyecto

* **Título sugerido:** *Diseño, Implementación y Validación de una Arquitectura Hardware-in-the-Loop (HIL) en Tres Capas para el Control de Nivel de Espuma en una Celda de Flotación Rougher Outokumpu OK-20*.
* **Repositorio oficial (GitHub):** `https://github.com/PART07-AUGUST/Arquitectura-HIL-Celda-OK20` (rama `main`).
* **Servicios desplegados en la nube (Render — Docker):**
  * **Capa 1 (Gemelo Digital / API FastAPI):** `https://capa1-gemelo-ok20.onrender.com` (Swagger: `/docs`, salud: `/health`).
  * **Capa 2 (Middleware Node-RED & Dashboard SCADA):** `https://capa2-nodered-ok20.onrender.com/dashboard/scada`.
* **Controlador físico utilizado (Capa 3):**
  * **PLC:** Siemens SIMATIC **S7-1200 CPU 1214C DC/DC/Rly** (`6ES7 214-1HG40-0XB0`).
  * **Firmware online real:** `V4.7.3` (configurado como `V4.5` en TIA Portal V17 por compatibilidad descendente).
  * **Red industrial:** IP `192.168.0.1`, puerto OPC UA `4840`, política de seguridad `None` (pruebas de laboratorio), licencia declarada `SIMATIC OPC UA S7-1200 Basic`.
  * **Software de ingeniería:** Siemens TIA Portal V17 (ejecutado en VMware Workstation en modo red *Bridged*).

---

## 2. Resumen Ejecutivo y Alcance HIL

Se implementó un sistema ciberfísico **Hardware-in-the-Loop (HIL)** desacoplado en tres capas para validar el control automático de la altura del colchón de espuma (`Setpoint = 250 mm`) en una celda de flotación Rougher **Outokumpu OK-20**:

* **Sensores y actuadores 100 % virtuales (Capa 1):** Los transmisores `LIT-101`, `FIT-101`, `FIT-102` y las válvulas `LCV-101` (dardo) y `FCV-102` (aire) se simulan matemáticamente en tiempo real en Python. No se conectan sensores ni actuadores físicos al PLC.
* **Controlador industrial 100 % físico (Capa 3):** El algoritmo `PID_Compact` se ejecuta de forma real y determinística dentro de la interrupción cíclica `OB30 (500 ms)` del PLC físico Siemens S7-1200.
* **Integración IT/OT nube–laboratorio (Capa 2 + Edge Bridge):** Las Capas 1 y 2 se desplegaron en contenedores Docker sobre **Render**. Para enlazar de forma segura la red local privada del laboratorio (`192.168.0.1:4840`) con la nube sin exponer el puerto `4840` a internet, se implementó un **Edge Gateway (`edge_bridge`)** en Python sobre la PC conectada al PLC, manteniendo el lazo cerrado cada `0.5 s` mediante **OPC UA** local y **HTTPS/JSON** saliente.

---

## 3. Arquitectura del Sistema

```mermaid
flowchart LR
    subgraph LAB["Red Local del Laboratorio (Ethernet + Wi-Fi)"]
        PLC["CAPA 3: PLC Fisico Siemens S7-1200\nCPU 1214C FW V4.7.3 (192.168.0.1)\nOPC UA Server :4840\nOK20_Interface (ns=4) + DB_Flotacion_OK20\nOB30: PID_Compact (500 ms)"]
        EDGE["Edge Bridge (Python - asyncua / httpx)\nCiclo 0.5 s\nLee MV -> HTTPS -> Escribe PV, Q_in, Q_air"]
        PLC <-->|"Ethernet Local\nOPC UA TCP :4840"| EDGE
    end

    subgraph CLOUD["Nube — Render (Contenedores Docker)"]
        C2["CAPA 2: Middleware & SCADA (Node-RED)\nPOST /api/plc/sync\nDashboard SCADA (/dashboard/scada)"]
        C1["CAPA 1: Gemelo Digital OK-20 (Python / FastAPI)\nPOST /step (Euler dt = 0.5 s)\nEDO Hidrodinamica + Gas Holdup + Ruido"]
        C2 <-->|"HTTPS / JSON\nPOST /step"| C1
    end

    EDGE <-->|"HTTPS saliente (Wi-Fi)\nPOST /api/plc/sync"| C2
```

### Justificación de diseño del patrón Edge Bridge (IIoT)
* El PLC físico reside en una subred privada (`192.168.0.1/24`) sin IP pública.
* Exponer el puerto `4840` del PLC directamente a internet vulnera las buenas prácticas de ciberseguridad OT y suele fallar detrás de túneles TCP debido al intercambio de *Endpoint URL* internas en el *handshake* OPC UA.
* Al ejecutar `edge_bridge` en la PC del laboratorio (tarjeta Ethernet con IP fija `192.168.0.240` y *Default Gateway* vacío + Wi-Fi con salida a internet), la comunicación OT permanece aislada en la LAN y la sincronización hacia Render viaja cifrada por HTTPS saliente.

---

## 4. Capa 1 — Gemelo Digital de Proceso (`capa1_gemelo/`)

### 4.1 Modelo Matemático Implementado
El proceso hidrodinámico de la celda OK-20 combina balance volumétrico de pulpa con desplazamiento de nivel aparente por retención de gas (*gas holdup*):

$$\frac{dh_{pulpa}}{dt} = \frac{Q_{in}(t) - Q_{out}(u_v, h_{pulpa}) - Q_{conc}(Q_{air})}{A_{celda}}$$

$$Q_{out} = K_V \cdot u_v \cdot \sqrt{\max\left(0.1,\ \frac{h_{pulpa}}{2.28}\right)}, \qquad Q_{conc} = 8.5 \cdot \frac{Q_{air}}{6.5}$$

$$h_{espuma}(t) = \text{clamp}\Big(\big(H_{rebose} - (h_{pulpa}(t) + \alpha \cdot Q_{air}(t))\big)\cdot 1000 + \eta(t),\ 0,\ 500\Big)\quad [\text{mm}]$$

Integración numérica por el **método de Euler** con paso `dt = 0.5 s` (`dt_horas = dt / 3600`), limitando $h_{pulpa} \in [1.50,\ 2.68]\ \text{m}$ y con perturbaciones automáticas:
* $Q_{in}(t) = \text{clamp}\big(150.0 + 18.0\sin(2\pi t / 180) + \mathcal{N}(0,\ 1.5),\ 90.0,\ 210.0\big)\ [\text{m}^3/\text{h}]$
* $Q_{air}(t) = 6.5 + 0.8\cos(2\pi t / 120) + \mathcal{N}(0,\ 0.08)\ [\text{Nm}^3/\text{min}]$
* Ruido de medición del sensor virtual `LIT-101`: $\eta(t) \sim \mathcal{N}(0,\ 1.2)\ [\text{mm}]$.

### 4.2 Parámetros Oficiales y Condiciones Iniciales

| Parámetro / Variable | Símbolo | Valor | Unidad |
| :--- | :---: | :---: | :--- |
| Área transversal efectiva | $A_{celda}$ | `7.5` | $\text{m}^2$ |
| Altura de rebose | $H_{rebose}$ | `2.70` | $\text{m}$ |
| Coeficiente hidráulico de válvula dardo | $K_V$ | `215.0` | $\text{m}^3/\text{h}$ al 100 % |
| Factor de *gas holdup* | $\alpha$ | `0.028` | $\text{m}/(\text{Nm}^3/\text{min})$ |
| Nivel inicial de pulpa | $h_{pulpa,0}$ | `2.28` | $\text{m}$ (rango `1.50–2.68 m`) |
| Altura inicial de espuma (Setpoint) | $h_{espuma,0}$ | `250.0` | $\text{mm}$ (rango `0–500 mm`) |
| Caudal de alimentación inicial | $Q_{in,0}$ | `150.0` | $\text{m}^3/\text{h}$ (rango operativo `120–180`) |
| Flujo de aire inicial | $Q_{air,0}$ | `6.5` | $\text{Nm}^3/\text{min}$ (rango operativo `4.0–9.0`) |
| Apertura inicial válvula dardo (`LCV-101`) | $u_{v,0}$ | `52.0` | $\%$ (rango `0–100 %`) |

### 4.3 Arquitectura de Software y Pruebas Unitarias
* **Stack:** Python 3.12, FastAPI, Pydantic, Uvicorn, Docker (`capa1_gemelo/Dockerfile`).
* **Buenas prácticas:** Separación de dominio y API, **una clase por archivo** (`CellParameters`, `CellState`, `DisturbanceGenerator`, `LevelSensor`, `Ok20ProcessModel`, `StepCommand`, `StepResponse`, `DisturbanceCommand`, `HealthResponse`).
* **Endpoints:** `POST /step`, `GET /health`, `GET /api/v1/state`, `POST /api/v1/disturbance`, `POST /api/v1/reset`, `GET /docs`.
* **Validación automatizada (`pytest` en Docker):** **7/7 pruebas unitarias y de integración en `PASS`** (condiciones iniciales, apertura de válvula dardo, perturbación de `Q_in`, efecto de *gas holdup*, límites `[1.50, 2.68]` m y endpoints REST).

---

## 5. Capa 2 — Middleware, SCADA y Puente Edge (`capa2_nodered/` y `edge_bridge/`)

### 5.1 Middleware y SCADA Desacoplado en Node-RED (`capa2_nodered/`)
* **Stack:** Node-RED 4.0.9 empaquetado en Docker y desplegado en Render, con **separación estricta de responsabilidades**:
  * `capa2_nodered/flows.json`: contiene únicamente los flujos de orquestación HIL (`POST /api/plc/sync`, `GET /api/scada/state`, `POST /api/scada/scenario`, `POST /api/scada/reset` y redirección `/dashboard/scada -> /scada/`).
  * `capa2_nodered/public/scada/` (`index.html`, `styles.css`, `scada.js`): servido nativamente por `httpStatic`, completamente independiente de `flows.json`.
* **Dashboard SCADA (`/scada/` y `/dashboard/scada`):**
  * **Selector de 7 Escenarios de Prueba HIL:** `normal`, `carga_alta` (`Q_in = 185 m³/h`), `descarga_baja` (`Q_in = 110 m³/h`), `sobrecarga_extrema` (`Q_in = 205 m³/h`), `anomalia_aire` (`Q_air = 9.8 Nm³/min`), `anomalia_sensor_ruido` (`±25 mm` en `LIT-101`), `anomalia_sensor_congelado` (`LIT-101` trabado) + botón `Reiniciar Celda`.
  * **Monitor de Detección de Anomalías en Vivo:** detecta automáticamente espuma baja (`< 180 mm`, arrastre de ganga), espuma alta (`> 320 mm`, coalescencia), sobrecarga/descarga en `FIT-101` (`< 120` o `> 180 m³/h`), aire fuera de banda en `FIT-102` (`< 4` o `> 9 Nm³/min`), saturación de válvula `LCV-101` (`<= 2 %` o `>= 98 %`), sensor congelado (`>= 6` ciclos idénticos), saltos bruscos de ruido (`ΔPV > 20 mm`) y caída de comunicación OPC UA (`> 3.5 s`).
  * 4 medidores SVG ISA (`LIT-101`, `LCV-101`, `FIT-101`, `FIT-102`) y 2 gráficas de tendencia en tiempo real (`PV vs SP 250 mm` y `MV %`).

### 5.2 Conector Edge (`edge_bridge/`)
* **Stack:** Python (`asyncua>=1.1.8`, `httpx`, `python-dotenv`), diseño modular con 1 clase por archivo (`BridgeConfig`, `PlcOpcUaClient`, `RenderSyncClient`, `BridgeRunner`).
* **Operación cada `0.5 s`:**
  1. Lee `MV_Valvula_Dardo` del PLC S7-1200 vía OPC UA local (`opc.tcp://192.168.0.1:4840`).
  2. Envía `{"dt": 0.5, "mv_valvula": mv}` a `POST https://capa2-nodered-ok20.onrender.com/api/plc/sync`.
  3. Escribe `PV_Altura_Espuma`, `Perturbacion_Qin` y `Flujo_Aire_Qair` como tipo `Float` (sin timestamps) de vuelta en `DB_Flotacion_OK20` del PLC.

---

## 6. Capa 3 — Controlador Industrial Físico (`capa3_plc_tia/`)

### 6.1 Bloques y Configuración en TIA Portal V17
* **Fuentes SCL importadas:** `01_DB_Flotacion_OK20.scl` (bloque global `DB_Flotacion_OK20 [DB4]` con acceso optimizado `TRUE`), `02_FB_Diagnostico_OK20.scl` (supervisión no intrusiva) y bloque de respaldo `03_FB_PID_OK20_ALTERNATIVO.scl` (no conectado simultáneamente).
* **Interrupción cíclica `OB_PID_Flotacion [OB30]`:** periodo **`500 ms`** (`500000 µs`).
* **Controlador `PID_Compact` (`DB_PID_Flotacion [DB3]`):**
  * `Setpoint`: `"DB_Flotacion_OK20".SP_Altura_Espuma` (`250.0 mm`)
  * `Input`: `"DB_Flotacion_OK20".PV_Altura_Espuma` (valor REAL en ingeniería, sin `Input_PER`)
  * `Output`: `"DB_Flotacion_OK20".MV_Valvula_Dardo` (valor REAL `0.0–100.0 %`, sin `Output_PER`)
  * **Parámetros:** `Kp = 1.8`, `Ti = 25.0 s`, `Td = 2.0 s`, muestreo `0.5 s`, límites `0.0–100.0 %`, modo automático tras reinicio (`Mode = 3`).
  * **Sentido de actuación (`InvertControlLogic = FALSE`):** Abrir la válvula dardo (`MV` $\uparrow$) incrementa $Q_{out}$, disminuye $h_{pulpa}$ y **aumenta** la altura de espuma `PV` ($\frac{\partial PV}{\partial MV} > 0$). Por ello, ante un error positivo ($e = SP - PV > 0$), el PID debe incrementar `MV`.

### 6.2 Tabla de NodeIds Reales Descubiertos en el PLC Físico (`OK20_Interface`)
Al crear la *Server Interface* `OK20_Interface` en el S7-1200 y ejecutar `capa3_plc_tia/validar_plc_opcua.py`, el PLC asignó el namespace **`ns=4`** (`http://OK20_Interface`):

| Variable (`DB_Flotacion_OK20`) | Tipo PLC / OPC UA | Valor inicial | NodeId real descubierto | Dirección en el lazo HIL |
| :--- | :---: | :---: | :---: | :--- |
| `PV_Altura_Espuma` | `Real` / `Float` | `250.0 mm` | **`ns=4;i=3`** | Edge Bridge $\rightarrow$ PLC (escritura) |
| `SP_Altura_Espuma` | `Real` / `Float` | `250.0 mm` | **`ns=4;i=4`** | Referencia interna del PLC |
| `MV_Valvula_Dardo` | `Real` / `Float` | `52.0 %` | **`ns=4;i=5`** | PLC $\rightarrow$ Edge Bridge (lectura) |
| `Perturbacion_Qin` | `Real` / `Float` | `150.0 m³/h` | **`ns=4;i=6`** | Edge Bridge $\rightarrow$ PLC (monitoreo `FIT-101`) |
| `Flujo_Aire_Qair` | `Real` / `Float` | `6.5 Nm³/min` | **`ns=4;i=7`** | Edge Bridge $\rightarrow$ PLC (monitoreo `FIT-102`) |

---

## 7. Pruebas Realizadas e Incidencias Técnicas Resueltas

### 7.1 Resultados de Validación contra Hardware Físico (`192.168.0.1:4840`)
* **Conectividad de red y puerto OPC UA (`P01`):** `Test-NetConnection 192.168.0.1 -Port 4840` $\rightarrow$ `PingSucceeded: True (1 ms)`, `TcpTestSucceeded: True` (**PASS**).
* **Sesión OPC UA y descubrimiento de variables (`P02`, `P03`, `P04`, `P13`):** 5 namespaces detectados, 5/5 variables descubiertas en `ns=4`, `ServerState = 0 (Running)`, `FW: V.4.7.3`, `PID_Error_Activo = False`, `PID_Modo_Actual = 3` (**PASS**).
* **Lazo cerrado HIL completo en vivo:** Se verificó la comunicación continua `PLC S7-1200 <-> edge_bridge <-> Capa 2 Render <-> Capa 1 Render`. Ante una condición de celda inundada (`h_pulpa = 2.68 m`, `PV = 0 mm`), el `PID_Compact` físico abrió `LCV-101` al `100.0 %` (`Q_out = 219.05 m³/h > Q_in = 144.8 m³/h`), drenó la pulpa y recuperó la altura de espuma hacia el setpoint de `250 mm`, visualizándose en tiempo real en el SCADA de Render y en TIA Portal Online.

### 7.2 Problemas Reales Encontrados y Soluciones Aplicadas *(Sección de alto valor técnico)*
1. **`BadNodeIdUnknown` en Siemens S7-1200:** A diferencia de los S7-1500, el S7-1200 no publica automáticamente los bloques DB en `ns=3`. *Solución:* se creó la *Server Interface* explícita `OK20_Interface` en TIA Portal V17 y se descubrieron los `NodeId` reales en `ns=4` mediante script de exploración OPC UA.
2. **Incompatibilidad de `asyncua 1.1.5` con Python 3.14:** Arrojaba `TypeError: issubclass() arg 1 must be a class` al abrir el canal seguro. *Solución:* actualización de la dependencia a `asyncua>=1.1.8`.
3. **Rechazo de escritura OPC UA en S7-1200 (`BadWriteNotSupported`):** El servidor OPC UA del S7-1200 rechaza peticiones `Write` que incluyen `SourceTimestamp` o `StatusCode`. *Solución:* escritura explícita del atributo `Value` mediante `write_attribute(ua.AttributeIds.Value, ua.DataValue(ua.Variant(val, ua.VariantType.Float)))` sin timestamps.
4. **Enlace entre red local del PLC y nube (Render):** Render no puede iniciar conexiones TCP hacia la IP privada `192.168.0.1:4840`. *Solución:* implementación del `edge_bridge` en Python sobre la PC con doble interfaz (Ethernet sin *Default Gateway* + Wi-Fi) consumiendo `POST /api/plc/sync` por HTTPS.

---

## 8. Sugerencia de Figuras y Evidencias para Adjuntar en el Informe

Para completar el documento final en Word/LaTeX, se recomienda incluir estas 6 capturas:
1. **Figura 1:** Diagrama de arquitectura HIL en 3 capas + Edge Bridge (puede generarse desde el bloque Mermaid de la Sección 3).
2. **Figura 2:** Documentación interactiva Swagger de Capa 1 en Render (`https://capa1-gemelo-ok20.onrender.com/docs`) y salida de `pytest` (`7 passed`).
3. **Figura 3:** Flujo de orquestación en Node-RED desplegado en Render (`POST /api/plc/sync` $\rightarrow$ `POST /step` $\rightarrow$ SCADA).
4. **Figura 4:** Configuración en TIA Portal V17 (`OB_PID_Flotacion [OB30]` con `PID_Compact` y tabla `OK20_Interface` con 0 errores).
5. **Figura 5:** Salida de consola de `validar_plc_opcua.py` mostrando `P01–P04` y `P13` en `PASS` y los `NodeId` reales en `ns=4`.
6. **Figura 6:** Dashboard SCADA en Render (`https://capa2-nodered-ok20.onrender.com/dashboard/scada`) en estado **`CONECTADO`** mostrando las curvas reales de `PV vs SP (250 mm)` y `MV (%)`, junto con `DB_Flotacion_OK20` en TIA Portal Online.

---

## 9. Conclusiones Base (para redactar en el informe)
* Se validó exitosamente una arquitectura **HIL en 3 capas** integrando simulación física en la nube (Python/FastAPI + Node-RED en Render) con un controlador industrial físico **Siemens S7-1200**, demostrando interoperabilidad real IT/OT mediante **OPC UA** y **HTTPS/JSON**.
* La separación modular en contenedores Docker y variables de entorno permitió probar, desplegar y depurar cada capa de forma independiente sin modificar la lógica de control ni acoplar direcciones IP fijas en el código fuente.
* El lazo cerrado con `PID_Compact` en `OB30 (500 ms)` demostró respuesta física consistente ($\frac{\partial PV}{\partial MV} > 0$, `InvertControlLogic = FALSE`), capacidad de recuperación ante perturbaciones de caudal `Q_in` y acoplamiento realista por *gas holdup* (`Q_air`).
