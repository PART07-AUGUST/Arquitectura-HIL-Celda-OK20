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
    nodeIdPv: process.env.NODE_ID_PV || 'ns=4;s="DB_Flotacion_OK20"."PV_Altura_Espuma"',
    nodeIdMv: process.env.NODE_ID_MV || 'ns=4;s="DB_Flotacion_OK20"."MV_Valvula_Dardo"',
    nodeIdSpAire: process.env.NODE_ID_SP_AIRE || 'ns=4;s="DB_Flotacion_OK20"."SP_Flujo_Aire"',
    setpointMm: Number(process.env.SETPOINT_ESPUMA_MM || 250)
  }
};
