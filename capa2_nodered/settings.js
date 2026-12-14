module.exports = {
  flowFile: "flows.json",
  flowFilePretty: true,
  uiPort: process.env.PORT || 1880,
  diagnostics: {
    enabled: true,
    ui: true
  },
  logging: {
    console: {
      level: "info",
      metrics: false,
      audit: false
    }
  },
  editorTheme: {
    page: {
      title: "Capa 2 — Middleware & SCADA OK-20"
    },
    tours: false
  },
  functionExternalModules: false,
  functionGlobalContext: {
    twinApiUrl: process.env.TWIN_API_URL || "http://capa1-gemelo:8000",
    plcOpcuaEndpoint: process.env.PLC_OPCUA_ENDPOINT || "opc.tcp://192.168.50.10:4840",
    nodeIdPv: process.env.NODE_ID_PV || 'ns=3;s="DB_Flotacion_OK20"."PV_Altura_Espuma"',
    nodeIdMv: process.env.NODE_ID_MV || 'ns=3;s="DB_Flotacion_OK20"."MV_Valvula_Dardo"',
    nodeIdQin: process.env.NODE_ID_QIN || 'ns=3;s="DB_Flotacion_OK20"."Perturbacion_Qin"',
    nodeIdQair: process.env.NODE_ID_QAIR || 'ns=3;s="DB_Flotacion_OK20"."Flujo_Aire_Qair"',
    setpointMm: Number(process.env.SETPOINT_ESPUMA_MM || 250)
  }
};
