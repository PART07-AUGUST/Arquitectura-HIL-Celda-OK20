module.exports = {
  flowFile: "flows.json",
  flowFilePretty: true,
  uiPort: process.env.PORT || 1880,
  httpStatic: "/data/public",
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
    plcOpcuaEndpoint: process.env.PLC_OPCUA_ENDPOINT || "opc.tcp://192.168.0.1:4840",
    nodeIdPv: process.env.NODE_ID_PV || "ns=4;i=3",
    nodeIdMv: process.env.NODE_ID_MV || "ns=4;i=5",
    nodeIdQin: process.env.NODE_ID_QIN || "ns=4;i=6",
    nodeIdQair: process.env.NODE_ID_QAIR || "ns=4;i=7",
    setpointMm: Number(process.env.SETPOINT_ESPUMA_MM || 250)
  }
};
