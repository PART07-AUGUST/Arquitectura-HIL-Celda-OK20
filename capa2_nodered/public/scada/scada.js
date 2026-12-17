(function () {
  "use strict";

  const SCENARIO_META = {
    normal: {
      label: "NORMAL",
      desc: "Operación nominal oficial (Q_in sinusoidal 150 ± 18 m³/h, Q_air 6.5 ± 0.8 Nm³/min)"
    },
    carga_alta: {
      label: "CARGA ALTA",
      desc: "Prueba de carga / subida: Q_in = 185 m³/h (espuma tiende a bajar, PLC abre LCV-101)"
    },
    descarga_baja: {
      label: "DESCARGA / BAJADA",
      desc: "Prueba de descarga / bajada: Q_in = 110 m³/h (espuma tiende a subir, PLC cierra LCV-101)"
    },
    sobrecarga_extrema: {
      label: "SOBRECARGA EXTREMA",
      desc: "Caudal extremo Q_in = 205 m³/h para probar alarma de sobrecarga y saturación de válvula"
    },
    anomalia_aire: {
      label: "ANOMALÍA AIRE",
      desc: "Inyección elevada Q_air = 9.8 Nm³/min (acoplamiento por gas holdup y alarma FIT-102)"
    },
    anomalia_sensor_ruido: {
      label: "RUIDO LIT-101",
      desc: "Anomalía de sensor virtual LIT-101 con interferencia fuerte (±25 mm)"
    },
    anomalia_sensor_congelado: {
      label: "SENSOR CONGELADO",
      desc: "Anomalía de transmisor LIT-101 trabado enviando la última lectura fija"
    }
  };

  const state = {
    pvHistory: [],
    mvHistory: [],
    maxPoints: 120,
    lastUpdatedMs: 0,
    lastPv: null,
    samePvCount: 0,
    activeScenario: "normal"
  };

  const els = {
    hdrSp: document.getElementById("hdr-sp"),
    hdrConnPill: document.getElementById("hdr-conn-pill"),
    hdrConnDot: document.getElementById("hdr-conn-dot"),
    hdrConnText: document.getElementById("hdr-conn-text"),
    scenarioBadge: document.getElementById("active-scenario-badge"),
    scenarioDesc: document.getElementById("scenario-desc"),
    anomalyPanel: document.getElementById("anomaly-panel"),
    anomalyTitle: document.getElementById("anomaly-title"),
    anomalyList: document.getElementById("anomaly-list"),
    anomalyCount: document.getElementById("anomaly-count"),
    plcEndpoint: document.getElementById("plc-endpoint"),
    plcBadge: document.getElementById("plc-badge"),
    plcDetail: document.getElementById("plc-detail"),
    cardSp: document.getElementById("card-sp"),
    valError: document.getElementById("val-error"),
    valHpulpa: document.getElementById("val-hpulpa"),
    valTsim: document.getElementById("val-tsim"),
    valPv: document.getElementById("val-pv"),
    valMv: document.getElementById("val-mv"),
    valQin: document.getElementById("val-qin"),
    valQair: document.getElementById("val-qair"),
    needlePv: document.getElementById("needle-pv"),
    needleMv: document.getElementById("needle-mv"),
    needleQin: document.getElementById("needle-qin"),
    needleQair: document.getElementById("needle-qair"),
    linePv: document.getElementById("line-pv"),
    lineMv: document.getElementById("line-mv"),
    emptyPv: document.getElementById("empty-pv"),
    emptyMv: document.getElementById("empty-mv"),
    resetBtn: document.getElementById("btn-reset-cell")
  };

  const scenarioButtons = Array.from(document.querySelectorAll(".sc-btn[data-scenario]"));

  function setNeedle(el, value, min, max) {
    const clamped = Math.max(min, Math.min(max, value));
    const ratio = (clamped - min) / (max - min);
    const deg = -90 + ratio * 180;
    el.setAttribute("transform", "rotate(" + deg.toFixed(1) + " 110 110)");
  }

  function renderPolyline(el, series, min, max) {
    if (!series.length) {
      el.setAttribute("points", "");
      return;
    }
    const xStart = 48;
    const xWidth = 536;
    const yBottom = 190;
    const yHeight = 170;
    const denom = Math.max(1, state.maxPoints - 1);
    const points = series.map(function (v, idx) {
      const x = xStart + (idx / denom) * xWidth;
      const ratio = (Math.max(min, Math.min(max, v)) - min) / (max - min);
      const y = yBottom - ratio * yHeight;
      return x.toFixed(1) + "," + y.toFixed(1);
    });
    el.setAttribute("points", points.join(" "));
  }

  function renderScenarioHighlight(scenarioKey) {
    const key = SCENARIO_META[scenarioKey] ? scenarioKey : "normal";
    state.activeScenario = key;
    const meta = SCENARIO_META[key];
    els.scenarioBadge.textContent = "ACTIVO: " + meta.label;
    els.scenarioDesc.textContent = meta.desc;
    scenarioButtons.forEach(function (btn) {
      btn.classList.toggle("is-active", btn.dataset.scenario === key);
    });
  }

  function detectAnomalies(connected, t) {
    const alerts = [];
    if (!connected) {
      alerts.push({ severity: "crit", text: "OPC UA: Sin respuesta del PLC S7-1200 (> 3.5 s)" });
      return alerts;
    }
    if (!t) {
      return alerts;
    }
    if (t.pv_mm < 180) {
      alerts.push({ severity: "crit", text: "LIT-101: Espuma baja (" + t.pv_mm.toFixed(1) + " mm) — riesgo de arrastre de ganga" });
    } else if (t.pv_mm > 320) {
      alerts.push({ severity: "warn", text: "LIT-101: Espuma alta (" + t.pv_mm.toFixed(1) + " mm) — riesgo de coalescencia" });
    }
    if (t.q_in > 180) {
      alerts.push({ severity: "crit", text: "FIT-101: Sobrecarga de alimentación (" + t.q_in.toFixed(1) + " m³/h > 180)" });
    } else if (t.q_in < 120) {
      alerts.push({ severity: "warn", text: "FIT-101: Descarga / baja carga (" + t.q_in.toFixed(1) + " m³/h < 120)" });
    }
    if (t.q_air > 9.0 || t.q_air < 4.0) {
      alerts.push({ severity: "warn", text: "FIT-102: Flujo de aire fuera de banda (" + t.q_air.toFixed(2) + " Nm³/min)" });
    }
    if (t.mv_pct >= 98.0) {
      alerts.push({ severity: "crit", text: "LCV-101: Válvula dardo saturada ALTA (" + t.mv_pct.toFixed(1) + " %)" });
    } else if (t.mv_pct <= 2.0) {
      alerts.push({ severity: "warn", text: "LCV-101: Válvula dardo saturada BAJA (" + t.mv_pct.toFixed(1) + " %)" });
    }
    if (state.samePvCount >= 6) {
      alerts.push({ severity: "crit", text: "LIT-101: Sensor virtual congelado (" + state.samePvCount + " ciclos idénticos)" });
    }
    if (state.pvHistory.length >= 2) {
      const prev = state.pvHistory[state.pvHistory.length - 2];
      const delta = Math.abs(t.pv_mm - prev);
      if (delta > 20.0) {
        alerts.push({ severity: "warn", text: "LIT-101: Ruido / salto brusco detectado (Δ=" + delta.toFixed(1) + " mm)" });
      }
    }
    return alerts;
  }

  function renderAnomalies(connected, telemetry) {
    const alerts = detectAnomalies(connected, telemetry);
    els.anomalyCount.textContent = alerts.length + (alerts.length === 1 ? " anomalía activa" : " anomalías activas");
    els.anomalyList.innerHTML = "";

    if (alerts.length === 0) {
      els.anomalyPanel.className = "anomaly-banner anomaly-ok";
      els.anomalyTitle.textContent = "OPERACIÓN NORMAL — Todas las variables dentro de banda operativa";
      return;
    }

    const hasCritical = alerts.some(function (a) { return a.severity === "crit"; });
    els.anomalyPanel.className = "anomaly-banner " + (hasCritical ? "anomaly-crit" : "anomaly-warn");
    els.anomalyTitle.textContent = hasCritical
      ? "ANOMALÍA CRÍTICA DETECTADA EN EL LAZO HIL"
      : "ADVERTENCIA OPERATIVA DETECTADA";

    alerts.forEach(function (alert) {
      const chip = document.createElement("span");
      chip.className = "anomaly-chip";
      chip.textContent = alert.text;
      els.anomalyList.appendChild(chip);
    });
  }

  function renderConnection(connected, endpoint, spMm) {
    els.hdrSp.textContent = String(spMm);
    els.cardSp.textContent = String(spMm);
    els.plcEndpoint.textContent = endpoint;

    els.hdrConnPill.className = "pill-conn " + (connected ? "pill-on" : "pill-off");
    els.hdrConnDot.className = "conn-dot " + (connected ? "dot-on" : "dot-off");
    els.hdrConnText.textContent = connected ? "PLC CONECTADO" : "ESPERANDO PLC";

    els.plcBadge.className = "badge " + (connected ? "badge-ok" : "badge-err");
    els.plcBadge.textContent = connected ? "CONECTADO" : "DESCONECTADO";
    els.plcDetail.textContent = connected
      ? "Enlace activo · PLC S7-1200 (OPC UA :4840)"
      : "Esperando PLC S7-1200 (OPC UA :4840)";
  }

  function applyTelemetry(t, spMm) {
    if (t.updated_at_ms !== state.lastUpdatedMs) {
      state.lastUpdatedMs = t.updated_at_ms;
      if (state.lastPv !== null && t.pv_mm === state.lastPv) {
        state.samePvCount += 1;
      } else {
        state.samePvCount = 0;
      }
      state.lastPv = t.pv_mm;

      state.pvHistory.push(t.pv_mm);
      state.mvHistory.push(t.mv_pct);
      if (state.pvHistory.length > state.maxPoints) state.pvHistory.shift();
      if (state.mvHistory.length > state.maxPoints) state.mvHistory.shift();
    }

    const err = spMm - t.pv_mm;
    els.valError.textContent = (err >= 0 ? "+" : "") + err.toFixed(1);
    els.valHpulpa.textContent = t.h_pulpa.toFixed(2);
    els.valTsim.textContent = t.t_sim.toFixed(1);

    els.valPv.textContent = t.pv_mm.toFixed(1);
    els.valMv.textContent = t.mv_pct.toFixed(1);
    els.valQin.textContent = t.q_in.toFixed(1);
    els.valQair.textContent = t.q_air.toFixed(2);

    setNeedle(els.needlePv, t.pv_mm, 0, 500);
    setNeedle(els.needleMv, t.mv_pct, 0, 100);
    setNeedle(els.needleQin, t.q_in, 90, 210);
    setNeedle(els.needleQair, t.q_air, 0, 12);

    renderPolyline(els.linePv, state.pvHistory, 0, 500);
    renderPolyline(els.lineMv, state.mvHistory, 0, 100);
    els.emptyPv.hidden = state.pvHistory.length > 0;
    els.emptyMv.hidden = state.mvHistory.length > 0;

    if (t.active_scenario) {
      renderScenarioHighlight(t.active_scenario);
    }
  }

  async function pollState() {
    try {
      const response = await fetch("/api/scada/state", { cache: "no-store" });
      if (!response.ok) return;
      const data = await response.json();
      const spMm = typeof data.sp_mm === "number" ? data.sp_mm : 250;
      renderConnection(Boolean(data.connected), data.endpoint || "opc.tcp://192.168.0.1:4840", spMm);
      if (data.telemetry) {
        applyTelemetry(data.telemetry, spMm);
      }
      renderAnomalies(Boolean(data.connected), data.telemetry);
    } catch (_err) {
      renderConnection(false, els.plcEndpoint.textContent, 250);
      renderAnomalies(false, null);
    }
  }

  async function selectScenario(scenarioName) {
    renderScenarioHighlight(scenarioName);
    try {
      await fetch("/api/scada/scenario", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ scenario: scenarioName })
      });
    } catch (_err) {
      // Polling will keep UI synchronized with backend state.
    }
  }

  async function resetCell() {
    state.pvHistory = [];
    state.mvHistory = [];
    state.samePvCount = 0;
    renderScenarioHighlight("normal");
    try {
      await fetch("/api/scada/reset", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({})
      });
    } catch (_err) {
      // Polling will keep UI synchronized with backend state.
    }
  }

  scenarioButtons.forEach(function (btn) {
    btn.addEventListener("click", function () {
      selectScenario(btn.dataset.scenario);
    });
  });

  els.resetBtn.addEventListener("click", resetCell);

  pollState();
  setInterval(pollState, 500);
})();
