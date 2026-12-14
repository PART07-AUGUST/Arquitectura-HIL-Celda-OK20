# Arquitectura HIL — Celda de Flotación Rougher OK-20

Arquitectura **Hardware-in-the-Loop (HIL)** en 3 capas para el control de altura de espuma en una celda de flotación **OK-20**:

1. **Capa 1 (`capa1_gemelo/`) — Gemelo Digital de Proceso (Python + FastAPI):**
   * Motor hidrodinámico ($\frac{dH_{pulpa}}{dt} = \frac{Q_{in} - Q_{out}}{A}$) integrado con RK4 (`dt = 50 ms`).
   * Actuadores simulados (`LCV-101` válvula dardo y `FCV-102` válvula de aire) y sensor virtual `LIT-101` (`PV_Altura_Espuma` en mm).
   * Comunicación exclusiva por **JSON/HTTP** (desplegable en **Render** con Docker).
2. **Capa 2 (`capa2_nodered/`) — Middleware & SCADA (Node-RED):**
   * Intercambia **JSON/HTTP** con Capa 1 y se conecta por **OPC UA (puerto 4840)** al PLC físico S7-1200 (Capa 3).
   * Incluye **Dashboard SCADA** en tiempo real (`/dashboard/scada`) con gráficas de `PV vs SP (250 mm)`, `MV (%)`, caudales e inyección de perturbaciones `Q_in`.
3. **Capa 3 (Hardware físico — Siemens TIA Portal + PLC S7-1200):**
   * `Servidor OPC UA` (TCP/IP puerto `4840`) $\leftrightarrow$ `DB_Flotacion_OK20` $\leftrightarrow$ `OB30: PID_Compact (500 ms)`.

---

## 1. Ejecución en Laboratorio con el PLC Físico (Capa 1 + Capa 2 en Docker)

1. Copia `.env.example` a `.env` y coloca la IP real y los `NodeId` del S7-1200.
2. Levanta ambos servicios:
   ```bash
   docker compose up --build
   ```
3. URLs disponibles:
   * **Capa 1 (API Swagger / Docs):** `http://localhost:8000/docs`
   * **Capa 2 (Editor Node-RED):** `http://localhost:1880`
   * **Capa 2 (Dashboard SCADA):** `http://localhost:1880/dashboard/scada`

### Ejecutar pruebas unitarias de Capa 1 en Docker
```bash
docker compose run --rm capa1-gemelo pytest -v
```

---

## 2. Despliegue de Capa 1 en Render (Producción)

1. Sube tus cambios a GitHub (`git push origin main`).
2. En tu proyecto `Architecture-HIL-Celda-OK20` de Render:
   * **+ Create new service** $\rightarrow$ **Web Service** $\rightarrow$ conecta `PART07-AUGUST/Arquitectura-HIL-Celda-OK20`.
   * **Runtime:** `Docker`
   * **Root Directory:** `capa1_gemelo`
   * **Health Check Path:** `/health`
3. En la PC del laboratorio, actualiza `TWIN_API_URL=https://<tu-servicio>.onrender.com` en `.env` y levanta solo Node-RED:
   ```bash
   docker compose up --build --no-deps capa2-nodered
   ```
