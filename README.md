# Arquitectura HIL — Celda de Flotación Rougher Outokumpu OK-20

Arquitectura **Hardware-in-the-Loop (HIL)** en 3 capas alineada a la especificación oficial del proyecto:

1. **Capa 1 (`capa1_gemelo/`) — Gemelo Digital de Proceso (Python + FastAPI):**
   * Parámetros oficiales (Tabla 2): $A_{celda} = 7.5\ \text{m}^2$, $H_{rebose} = 2.70\ \text{m}$, $K_V = 215.0\ \text{m}^3/\text{h}$, $\alpha = 0.028\ \text{m}/(\text{Nm}^3/\text{min})$, $h_{pulpa,0} = 2.28\ \text{m}$ (`1.50 – 2.68 m`), $Q_{in,0} = 150.0\ \text{m}^3/\text{h}$, $Q_{air,0} = 6.5\ \text{Nm}^3/\text{min}$, `LCV-101` inicial `52.0 %`.
   * Integración por **Euler** (`dt = 0.5 s`) vía **`POST /step`** con perturbación sinusoidal + ruido gaussiano y override manual opcional desde el SCADA.
   * Comunicación exclusiva por **JSON/HTTP** (desplegable en **Render** con Docker).
2. **Capa 2 (`capa2_nodered/`) — Middleware & SCADA (Node-RED):**
   * Ciclo cada **`0.5 s`** (Tabla 5): lee `MV_Valvula_Dardo` del PLC por **OPC UA (`ns=3`, puerto 4840)**, invoca `POST /step` en Capa 1 y escribe `PV_Altura_Espuma`, `Perturbacion_Qin` y `Flujo_Aire_Qair` en `DB_Flotacion_OK20`.
   * Dashboard SCADA en `/dashboard/scada` con tendencias `PV vs SP (250 mm)`, `MV (%)`, caudales y control manual/automático de `Q_in` (`120 – 180 m³/h`).
3. **Capa 3 (`capa3_plc_tia/` — Hardware físico Siemens TIA Portal V17 + PLC S7-1200):**
   * `Servidor OPC UA :4840` (`OK20_Interface`) $\leftrightarrow$ `DB_Flotacion_OK20` $\leftrightarrow$ `OB30: PID_Compact (500 ms)` (`K_p = 1.8`, `T_i = 25.0 s`, `T_d = 2.0 s`, `SP = 250.0 mm`).
   * Fuentes SCL importables en ASCII puro, tabla contractual OPC UA, guía paso a paso (`capa3_plc_tia/README_TIA_V17.md`), script de validación `P01–P13` (`capa3_plc_tia/validar_plc_opcua.py`) e informe HIL-07 (`capa3_plc_tia/INFORME_HIL07_CAPA3.md`).

---

## 1. Ejecución en Laboratorio con el PLC Físico (Docker)

1. Copia `.env.example` a `.env` y coloca la IP real del S7-1200.
2. Levanta Capa 1 + Capa 2:
   ```bash
   docker compose up --build
   ```
3. URLs disponibles:
   * **Capa 1 (API Swagger / Docs):** `http://localhost:8000/docs`
   * **Capa 2 (Editor Node-RED):** `http://localhost:1880`
   * **Capa 2 (Dashboard SCADA):** `http://localhost:1880/dashboard/scada`

### Pruebas unitarias de Capa 1 en Docker
```bash
docker compose run --rm capa1-gemelo pytest -v
```

---

## 2. Despliegue de Capa 1 en Render (Producción)

1. Sube los cambios a GitHub (`git push origin main`).
2. En tu proyecto `Architecture-HIL-Celda-OK20` de Render:
   * **+ Create new service** $\rightarrow$ **Web Service** $\rightarrow$ conecta `PART07-AUGUST/Arquitectura-HIL-Celda-OK20`.
   * **Runtime:** `Docker` | **Root Directory:** `capa1_gemelo` | **Health Check Path:** `/health`.
3. En la PC del laboratorio, actualiza `TWIN_API_URL=https://<tu-servicio>.onrender.com` en `.env` y levanta solo Node-RED:
   ```bash
   docker compose up --build --no-deps capa2-nodered
   ```
