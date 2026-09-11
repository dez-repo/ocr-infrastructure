# Node-RED com o fluxo "API Forzy Coleta": consulta /get_s1 e /get_s2 a cada 5 s,
# classifica (normal/atencao/alarme) e grava na coleção Motor_Forzy do MongoDB.
FROM nodered/node-red:4.0.9

RUN npm install --no-audit --no-fund --fetch-retries=5 \
    node-red-contrib-https@2.0.0 \
    node-red-contrib-mongodb4@3.4.0

# URLs do sensor e URI do Mongo vêm do ambiente (${...} no fluxo): nada de senha no git.
COPY --chown=node-red:node-red flows.json /data/flows.json
