Uma usina solar pode perder metade da geração e ninguém perceber por semanas.

Basta uma string desconectada, um cabo cortado ou um inversor em falha num sítio afastado, sem internet fixa e sem ninguém olhando o aplicativo.

Estou começando um projeto aberto para atacar esse problema com edge computing:

☀️ Um gateway industrial lê o inversor via Modbus
🧠 Decide na borda o que é normal e o que é problema
📡 Manda só o essencial pela rede 4G, via MQTT
💾 Guarda tudo localmente se a conexão cair, e envia depois
🚨 Alerta quando há falha elétrica ou a porta do quadro abre de madrugada

Tudo em Python, Docker e FastAPI, 100% simulado para qualquer pessoa clonar e rodar com um comando. A ideia é chegar ao hardware real no final da série.

Vou documentar cada fase aqui: arquitetura, erros, números e código.

Primeira fase já está no GitHub 👇
[link do repositório]

Se você trabalha com energia solar ou IoT industrial: qual falha mais te dá dor de cabeça em campo?

#iot #edgecomputing #energiasolar #python #mqtt #modbus #docker
