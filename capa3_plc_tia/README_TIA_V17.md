# Capa 3 — Guía de Importación y Configuración en TIA Portal V17 (S7-1200)

Esta carpeta contiene los archivos fuente importables (en **SCL ASCII puro**), la tabla contractual de variables, el script de validación OPC UA y el informe de estado para finalizar la **Capa 3** de la arquitectura Hardware-in-the-Loop (HIL) de la celda de flotación Rougher **Outokumpu OK-20**.

---

## 1. Inventario de archivos en `capa3_plc_tia/`

| Archivo | Propósito | Uso en TIA Portal V17 |
|---|---|---|
| `01_DB_Flotacion_OK20.scl` | Bloque de datos global `DB_Flotacion_OK20` con las 5 variables `REAL` obligatorias y variables auxiliares de diagnóstico. | **Obligatorio** — importar en *External source files*. |
| `02_FB_Diagnostico_OK20.scl` | Bloque `FB_Diagnostico_OK20` (supervisión de rangos, error `SP-PV`, saturación MV, contador de ciclos `OB30` para P12 y resumen de fallas para P13). Nunca escribe sobre `MV_Valvula_Dardo`. | **Recomendado** — importar en *External source files*. |
| `03_FB_PID_OK20_ALTERNATIVO.scl` | Controlador PID discreto en SCL con inicialización bumpless (`52.0 %`), anti-windup por clamping, saturación `0–100 %` y derivada filtrada sobre `-PV`. | **Solo respaldo** — **NO conectar en `OB30`** si `PID_Compact` funciona correctamente. |
| `TABLA_VARIABLES_OPCUA.csv` | Contrato completo de variables, tipos PLC/OPC UA, valores iniciales, permisos (`RD` / `RD/WR`) y columna de `NodeId_Real_Descubierto`. | Referencia para configurar `OK20_Interface` y documentar NodeIds reales. |
| `validar_plc_opcua.py` | Script en Python (`asyncua`) para ejecutar las pruebas `P01–P13`, descubrir los NodeIds reales sin asumir `ns=3`/`ns=4` y restaurar condiciones nominales. | Ejecutar desde el PC conectado por Ethernet al PLC (`192.168.0.1`). |
| `INFORME_HIL07_CAPA3.md` | Auditoría inicial, justificación técnica para exposición final, tabla de NodeIds reales y matriz de pruebas `PASS/FAIL/PENDIENTE`. | Actualizar con evidencias reales tras descarga y pruebas físicas. |

> **Nota sobre archivos `.ap17` / `.zap17`:** No se incluyen proyectos binarios ficticios. El archivo `.zap17` oficial debe generarse directamente desde TIA Portal V17 real mediante *Project -> Archive...* tras compilar y validar contra el PLC físico.

---

## 2. Separación entre pasos automatizados (SCL) y pasos manuales (TIA Portal V17)

| Tipo | Alcance exacto |
|---|---|
| **Automatizable mediante importación SCL** | Creación de `DB_Flotacion_OK20` con nombres exactos, tipos `REAL`, valores iniciales (`250.0`, `250.0`, `52.0`, `150.0`, `6.5`) y variables de diagnóstico; generación de `FB_Diagnostico_OK20` y del bloque de respaldo `FB_PID_OK20_ALTERNATIVO`. |
| **Intervención manual obligatoria en TIA Portal V17** | 1) Copia de seguridad `.zap17` del proyecto existente; 2) verificación de catálogo HW (`CPU 1214C DC/DC/Rly`, FW V4.5 en TIA V17 compatible con CPU física FW V4.7); 3) creación y parametrización de `OB30` (`500 ms` = `500000 us`); 4) inserción y parametrización del Objeto Tecnológico `PID_Compact`; 5) verificación de columnas *Accessible/Writable from HMI/OPC UA* en el DB; 6) creación de la Server Interface `OK20_Interface` y selección de licencia `SIMATIC OPC UA S7-1200 Basic`; 7) compilación HW/SW, descarga coordinada y monitorización en Watch Table. |

---

## 3. Notas críticas antes de empezar (TIA Portal V17 + S7-1200 FW V4.7)

1. **¿Por qué ocurría `BadNodeIdUnknown`?**
   - A diferencia de los S7-1500, los **S7-1200** **NO** publican automáticamente todos los bloques DB en `ns=3;s="DB"."Tag"` mediante una *Standard SIMATIC Server Interface*.
   - En S7-1200 el servidor OPC UA integrado **solo expone variables mapeadas explícitamente en una Server Interface** (en este proyecto: `OK20_Interface`).
   - Por eso el puerto `4840` respondía, la sesión OPC UA abría y los nodos de diagnóstico (`ns=0`) eran visibles, pero cualquier consulta a `ns=3;s="DB_Flotacion_OK20"."..."` devolvía `BadNodeIdUnknown`.
   - **No asumir `ns=3` ni `ns=4`:** una vez creada `OK20_Interface` y descargada al PLC, ejecuta `validar_plc_opcua.py` para descubrir los **NodeIds reales** asignados por el PLC.
2. **Compatibilidad TIA Portal V17 ↔ Firmware online V4.7:**
   - El catálogo nativo de TIA Portal V17 incluye S7-1200 hasta **FW V4.5**.
   - Siemens garantiza compatibilidad descendente: una CPU física **1214C DC/DC/Rly con FW V4.7** acepta la descarga de un proyecto configurado como **FW V4.5** en TIA V17 (aparecerá una advertencia informativa de diferencia de firmware en el diálogo de descarga, lo cual es normal).
3. **Licencia OPC UA sin compras adicionales:**
   - En *Device configuration -> CPU Properties -> Runtime licenses -> OPC UA*, verificar que esté seleccionada **`SIMATIC OPC UA S7-1200 Basic`** (declaración en TIA Portal; el S7-1200 no usa archivo de licencia ALM transferido a la CPU).
   - No activar `PUT/GET` ni instalar servidores OPC UA externos.
4. **Respaldo previo obligatorio:**
   - Antes de modificar el proyecto TIA Portal existente en el laboratorio, guardar una copia archivada en *Project -> Archive...* (`Respaldo_Previo_HIL07.zap17`).
   - Verificar que no existan bloques duplicados de flotación/PID antes de generar los nuevos bloques y no alterar otros programas presentes en el PLC.

---

## 4. Guía exacta paso a paso en TIA Portal V17

### Paso 1 — Abrir *External source files*
1. En el *Project tree*, expandir el PLC (`PLC_1 [CPU 1214C DC/DC/Rly]`).
2. Expandir la carpeta **External source files**.
3. Hacer doble clic en **Add new external file**.

### Paso 2 — Importar cada archivo SCL
1. Seleccionar e importar en orden:
   - `capa3_plc_tia/01_DB_Flotacion_OK20.scl`
   - `capa3_plc_tia/02_FB_Diagnostico_OK20.scl`
   - *(Opcional, solo si se desea tener el respaldo dentro del proyecto)* `capa3_plc_tia/03_FB_PID_OK20_ALTERNATIVO.scl`
2. Verificar que los archivos aparezcan listados bajo *External source files*.

### Paso 3 — Ejecutar *Generate blocks from source*
1. Clic derecho sobre `01_DB_Flotacion_OK20.scl` -> **Generate blocks from source**. Confirmar sobrescritura únicamente si ya existía un borrador incompleto de `DB_Flotacion_OK20`.
2. Clic derecho sobre `02_FB_Diagnostico_OK20.scl` -> **Generate blocks from source**.
3. *(Opcional)* Clic derecho sobre `03_FB_PID_OK20_ALTERNATIVO.scl` -> **Generate blocks from source**.

### Paso 4 — Identificar los bloques generados y verificar permisos del DB
1. Ir a **Program blocks** y confirmar la presencia de:
   - `DB_Flotacion_OK20` (Global DB, acceso optimizado `TRUE`)
   - `FB_Diagnostico_OK20` (FB)
   - `FB_PID_OK20_ALTERNATIVO` *(si se importó como respaldo)*
2. Abrir `DB_Flotacion_OK20` y comprobar los valores iniciales (*Start value*) exactos:
   - `PV_Altura_Espuma` (`Real`) = `250.0`
   - `SP_Altura_Espuma` (`Real`) = `250.0`
   - `MV_Valvula_Dardo` (`Real`) = `52.0`
   - `Perturbacion_Qin` (`Real`) = `150.0`
   - `Flujo_Aire_Qair` (`Real`) = `6.5`
3. En la misma vista de `DB_Flotacion_OK20`, verificar las columnas **Accessible from HMI/OPC UA** y **Writable from HMI/OPC UA**:
   - `PV_Altura_Espuma`: Accessible = **✓**, Writable = **✓**
   - `SP_Altura_Espuma`: Accessible = **✓**, Writable = **☐ (desmarcada — solo lectura)**
   - `MV_Valvula_Dardo`: Accessible = **✓**, Writable = **☐ (desmarcada — solo lectura)**
   - `Perturbacion_Qin`: Accessible = **✓**, Writable = **✓**
   - `Flujo_Aire_Qair`: Accessible = **✓**, Writable = **✓**
   - Variables auxiliares `Diag_*` / `PID_*`: Accessible = **✓**, Writable = **☐** (solo lectura si se exponen para P12/P13).
4. **Acceso optimizado vs no optimizado:** mantener **Optimized block access activado** (`S7_Optimized_Access := 'TRUE'`). El servidor OPC UA nativo del S7-1200 accede simbólicamente y no requiere direccionamiento absoluto ni `PUT/GET`.

### Paso 5 — Configurar `OB30` y `PID_Compact` (Controlador principal)
1. En *Program blocks*, doble clic en **Add new block** -> **Organization block (OB)** -> **Cyclic interrupt**.
2. Configurar:
   - **Name:** `Cyclic interrupt` (número **OB30**, activar *Manual* si TIA propone otro número).
   - **Cyclic time:** **`500000` µs** (= **`500 ms`**).
   - **Phase offset:** `0` µs.
   - **Language:** LAD (o FBD/SCL según preferencia del equipo; LAD facilita la inspección visual en la exposición).
3. En **Network 1** de `OB30`, arrastrar desde *Instructions -> Technology -> PID Control -> Compact PID* la instrucción **`PID_Compact`** (versión más reciente disponible en TIA V17, ej. V2.3/V2.4).
   - Aceptar la creación automática del bloque de datos de instancia (ej. `PID_Compact_OK20`).
4. Conectar los pines de `PID_Compact` en `OB30` **(NO usar `Input_PER` ni `Output_PER`, ya que no hay sensores ni actuadores físicos)**:
   - `Setpoint` := `"DB_Flotacion_OK20".SP_Altura_Espuma`
   - `Input` := `"DB_Flotacion_OK20".PV_Altura_Espuma`
   - `Output` := `"DB_Flotacion_OK20".MV_Valvula_Dardo`
   - `Reset` := `"DB_Flotacion_OK20".PID_Reset`
   - `State` -> `"DB_Flotacion_OK20".PID_Modo_Actual`
   - `Error` -> `"DB_Flotacion_OK20".PID_Error_Activo`
   - `ErrorBits` -> `"DB_Flotacion_OK20".PID_Error_Codigo`
5. Abrir el asistente de configuración de `PID_Compact` (icono de herramienta sobre el bloque):
   - **Basic settings:**
     - *Controller type:* `Length` (o `General`, unidad `mm`).
     - *Invert control logic:* **DESMARCADO (`FALSE`)**.
       - *Justificación física:* en la celda OK-20, `h_espuma = (H_rebose - h_pulpa - alpha * Q_air) * 1000`. Al abrir la válvula dardo (`MV` sube), aumenta `Q_out`, baja `h_pulpa` y **aumenta** la altura de espuma `PV`. Por tanto, cuando `PV < SP`, el error `e = SP - PV > 0` debe **aumentar** `MV` sobre su punto nominal (`52.0 %`).
     - *Activate Mode after CPU restart:* **Automatic mode (`Mode = 3`)**.
   - **Input/Output parameters:**
     - *Input:* **`Input`** (REAL directo, NO `Input_PER`).
     - *Output:* **`Output`** (REAL directo, NO `Output_PER`).
   - **Process value settings:**
     - *Process value high limit:* `500.0` mm
     - *Process value low limit:* `0.0` mm
   - **Output value limits:**
     - *Output value high limit:* `100.0` %
     - *Output value low limit:* `0.0` %
   - **PID parameters (activar *Enable manual entry*):**
     - *Proportional gain (`Kp` / `Gain`):* **`1.8`**
     - *Integral action time (`Ti`):* **`25.0` s**
     - *Derivative action time (`Td`):* **`2.0` s**
     - *Sampling time of PID algorithm:* **`0.5` s** (coincidente con `OB30 = 500 ms`; dejar automático sincronizado con OB30 o fijar explícitamente `0.5 s`).
     - *Derivative delay coefficient (`a`):* `0.2` (equivale a `N = 5`, filtro suave sobre ruido de `1.2 mm` del sensor virtual `LIT-101`).
     - *Proportional weighting (`b`):* `1.0` | *Derivative weighting (`c`):* `0.0` (derivada sobre medición para evitar picos ante cambios de SP).
   - **Inicialización sin saltos (*bumpless*):**
     - En la instancia `PID_Compact_OK20`, configurar `ManualValue = 52.0` y `SubstituteOutput = 52.0`.
     - Durante la puesta en marcha inicial, si se desea arrancar exactamente en `52.0 %` sin salto transitorio desde `0 %`, poner `Mode = 4` (Manual, salida `52.0 %`) con flanco en `ModeActivate` y pasar inmediatamente a `Mode = 3` (Automático, flanco en `ModeActivate`): `PID_Compact` precarga su integrador en `52.0 %` de forma *bumpless*.
6. En **Network 2** de `OB30`, arrastrar `FB_Diagnostico_OK20` (crear DB de instancia `Inst_Diagnostico_OK20`) y conectar sus entradas y salidas a `"DB_Flotacion_OK20"` (`PV_Altura_Espuma`, `SP_Altura_Espuma`, `MV_Valvula_Dardo`, `Perturbacion_Qin`, `Flujo_Aire_Qair`, `PID_Modo_Actual`, `PID_Error_Activo`, `PID_Error_Codigo` -> `Diag_Error_SP_PV_mm`, `Diag_PV_Fuera_Rango`, `Diag_Qin_Fuera_Rango`, `Diag_Qair_Fuera_Rango`, `Diag_MV_Saturada_Alta`, `Diag_MV_Saturada_Baja`, `Diag_Ciclos_OB30`, `Diag_Estado_OK`).
7. **Regla estricta de exclusividad:** **NO** llamar a `FB_PID_OK20_ALTERNATIVO` en `OB30` mientras `PID_Compact` esté presente. Solo usar el bloque alternativo si `PID_Compact` presentase una incompatibilidad técnica comprobada, y en ese caso desactivar/eliminar previamente `PID_Compact` de `OB30`.

### Paso 6 — Configurar la Server Interface OPC UA (`OK20_Interface`)
1. En *Device configuration -> CPU Properties -> OPC UA -> Server*:
   - Confirmar **Activate OPC UA server** = activado.
   - Confirmar puerto **4840** y dirección IP **`192.168.0.1`**.
   - Mantener políticas de seguridad/acceso existentes sin desactivar innecesariamente protecciones del PLC; si el Edge Bridge conecta sin usuario/certificado (*None / Anonymous*), confirmar que la política *No security* y *Guest authentication* coincidan con la configuración ya probada que permitió abrir sesión OPC UA.
   - En *Runtime licenses -> OPC UA*, confirmar **`SIMATIC OPC UA S7-1200 Basic`**.
2. En el *Project tree*, expandir **OPC UA communication -> Server interfaces**.
3. Doble clic en **Add new server interface**:
   - **Name:** `OK20_Interface`
   - **Type:** `Server interface` (estándar).
4. En el editor de `OK20_Interface`, desde el panel derecho (*OPC UA elements -> PLC -> Program blocks -> DB_Flotacion_OK20*), arrastrar hacia `OK20_Interface` las **5 variables obligatorias**:
   - `PV_Altura_Espuma` -> **Access level: `RD/WR`**
   - `SP_Altura_Espuma` -> **Access level: `RD`** (solo lectura)
   - `MV_Valvula_Dardo` -> **Access level: `RD`** (solo lectura)
   - `Perturbacion_Qin` -> **Access level: `RD/WR`**
   - `Flujo_Aire_Qair` -> **Access level: `RD/WR`**
5. *(Recomendado para automatizar P12 y P13 por OPC UA)* Arrastrar también como **solo lectura (`RD`)**:
   - `Diag_Ciclos_OB30` (`RD`)
   - `PID_Modo_Actual` (`RD`)
   - `PID_Error_Activo` (`RD`)
   - `PID_Error_Codigo` (`RD`)
6. Ejecutar **Consistency check** en la barra superior de `OK20_Interface` y confirmar 0 errores.

### Paso 7 — Compilar hardware y software
1. Clic derecho sobre el PLC en el *Project tree* -> **Compile -> Hardware (rebuild all)**.
2. Clic derecho sobre el PLC -> **Compile -> Software (rebuild all)**.
3. Revisar la pestaña *Info -> Compile* y capturar evidencia (0 errores).

### Paso 8 — Resolución de errores frecuentes de compilación en TIA V17

| Mensaje / Síntoma | Causa probable | Solución |
|---|---|---|
| *OPC UA server requires a runtime license* | No se seleccionó licencia en *Runtime licenses*. | CPU Properties -> *Runtime licenses -> OPC UA* -> seleccionar `SIMATIC OPC UA S7-1200 Basic`. |
| *Tag cannot be written via OPC UA* en `OK20_Interface` | La columna *Writable from HMI/OPC UA* está desmarcada en `DB_Flotacion_OK20`. | Marcar *Writable from HMI/OPC UA* únicamente en `PV_Altura_Espuma`, `Perturbacion_Qin` y `Flujo_Aire_Qair`. |
| *PID_Compact must be called in a cyclic interrupt OB* | Se llamó a `PID_Compact` desde `OB1`. | Mover la llamada exclusivamente a `OB30` (`500 ms`). |
| Advertencia de firmware V4.5 vs V4.7 al descargar | TIA V17 tiene catálogo hasta FW V4.5 y CPU física es FW V4.7. | Normal y soportado por Siemens; continuar la descarga tras verificar que no haya otros errores. |
| Error de memoria de trabajo o límite de nodos OPC UA | Demasiados nodos expuestos en interfaces. | Exponer solo las 5 variables obligatorias (y máximo 4 de diagnóstico). S7-1200 soporta ampliamente este conjunto reducido. |

### Paso 9 — Descarga coordinada al PLC físico
1. **Detener temporalmente** el Edge Bridge (`edge_bridge`) si estuviera ejecutándose.
2. Verificar que la tarjeta Ethernet del PC esté en la subred `192.168.0.x/24` (ej. `192.168.0.100`, máscara `255.255.255.0`, sin gateway en Ethernet para no interferir con Wi-Fi hacia Render).
3. Clic derecho sobre el PLC -> **Download to device -> Hardware and software (only changes)** (o *Hardware configuration* + *Software* si se habilitó/modificó la Server Interface OPC UA, lo cual requiere STOP breve de la CPU).
4. En *Load preview*, revisar que **no se borren otros programas** existentes y confirmar *Start module* al finalizar.

### Paso 10 — Confirmar CPU en estado `RUN`
1. Comprobar LED físico **RUN/STOP** en verde fijo y ausencia de LED **ERROR** parpadeante.
2. En TIA Portal (*Online & Diagnostics -> Diagnostics -> Diagnostic status / Diagnostics buffer*), confirmar:
   - Estado: **RUN**
   - Sin errores de licencia OPC UA ni errores de ciclo de `OB30`.
3. Guardar captura de pantalla y archivar el proyecto real como `.zap17` (*Project -> Archive...*).

### Paso 11 — Monitorizar variables con Watch Table
1. Ir a *Watch and force tables -> Add new watch table* y nombrarla `WT_Flotacion_OK20`.
2. Agregar:
   - `"DB_Flotacion_OK20".PV_Altura_Espuma`
   - `"DB_Flotacion_OK20".SP_Altura_Espuma`
   - `"DB_Flotacion_OK20".MV_Valvula_Dardo`
   - `"DB_Flotacion_OK20".Perturbacion_Qin`
   - `"DB_Flotacion_OK20".Flujo_Aire_Qair`
   - `"DB_Flotacion_OK20".PID_Modo_Actual`
   - `"DB_Flotacion_OK20".PID_Error_Activo`
   - `"DB_Flotacion_OK20".PID_Error_Codigo`
   - `"DB_Flotacion_OK20".Diag_Error_SP_PV_mm`
   - `"DB_Flotacion_OK20".Diag_MV_Saturada_Alta`
   - `"DB_Flotacion_OK20".Diag_MV_Saturada_Baja`
   - `"DB_Flotacion_OK20".Diag_Ciclos_OB30`
   - `"DB_Flotacion_OK20".Diag_Estado_OK`
3. Activar *Monitor all* (gafas) y confirmar que `Diag_Ciclos_OB30` incrementa exactamente **2 unidades por segundo** (`500 ms` por ciclo) y `PID_Modo_Actual = 3`.

---

## 5. Ejecución de pruebas con el PLC físico (`P01–P13`) y actualización de `edge_bridge`

1. **Solo lectura y descubrimiento real de NodeIds (`P01–P04` y `P13`):**
   ```powershell
   python capa3_plc_tia/validar_plc_opcua.py --endpoint opc.tcp://192.168.0.1:4840
   ```
2. **Batería completa (`P01–P13`, con escrituras controladas y restauración nominal automática):**
   > Asegurarse primero de que `edge_bridge` esté detenido y observar en paralelo `WT_Flotacion_OK20` en TIA Portal para validar `P08`.
   ```powershell
   python capa3_plc_tia/validar_plc_opcua.py --endpoint opc.tcp://192.168.0.1:4840 --ejecutar-escrituras
   ```
3. El script imprimirá:
   - El estado `PASS / FAIL / PENDIENTE` de cada prueba `P01–P13`.
   - Los **NodeIds reales** descubiertos en `OK20_Interface`.
   - El bloque exacto de variables `NODE_ID_MV`, `NODE_ID_PV`, `NODE_ID_QIN`, `NODE_ID_QAIR` para actualizar `edge_bridge/.env`.
4. **Criterio final de integración HIL:**
   - Una vez superadas `P01–P13` y actualizados los NodeIds reales en `edge_bridge/.env`, iniciar `edge_bridge` y validar el lazo cerrado conjunto contra:
     - Capa 1 (Render): `https://capa1-gemelo-ok20.onrender.com/docs`
     - Capa 2 (Render): `https://capa2-nodered-ok20.onrender.com/dashboard/scada`
     - Endpoint de sincronización: `POST https://capa2-nodered-ok20.onrender.com/api/plc/sync`
   - Solo después de esa prueba conjunta se podrá declarar completado el lazo HIL completo.
