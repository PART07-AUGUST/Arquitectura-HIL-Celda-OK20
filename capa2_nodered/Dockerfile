FROM nodered/node-red:4.0.9

USER node-red

WORKDIR /usr/src/node-red
COPY package.json /data/package.json
RUN cd /data && npm install --omit=dev --no-audit --no-fund

COPY settings.js /data/settings.js
COPY flows.json /data/flows.json
COPY public /data/public

ENV PORT=1880 \
    PLC_OPCUA_ENDPOINT=opc.tcp://192.168.0.1:4840

EXPOSE 1880

CMD ["npm", "start", "--", "--userDir", "/data"]
