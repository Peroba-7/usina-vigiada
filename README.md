# ☀️ Usina Vigiada

**Monitoramento e segurança de usina solar com edge computing.**
Gateway industrial lê o inversor via Modbus, detecta falhas e intrusões na borda e envia tudo para a nuvem por MQTT, sem perder dados quando o 4G cai.

![CI](https://github.com/SEU_USUARIO/usina-vigiada/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/python-3.12-blue)
![License](https://img.shields.io/badge/license-MIT-green)

![Dashboard](docs/dashboard.png)

> Projeto de portfólio, 100% simulado: qualquer pessoa clona e roda com um comando.
> O código de borda foi pensado para rodar no gateway **Robustel EG5120** (Debian 11 + Docker, ARM64),
> e também roda em Raspberry Pi ou no seu PC.

---

## Por que este projeto existe

Usinas solares pequenas costumam ficar em locais afastados, sem internet fixa e sem ninguém olhando.
Uma string desconectada pode passar semanas sem ser notada, e furto de cabos e equipamentos é um problema real.
A proposta é colocar inteligência **na borda**: o gateway decide o que é importante e só manda o essencial.

## Arquitetura

```mermaid
flowchart LR
    subgraph Campo
        INV[Inversor solar<br/>Modbus TCP/RTU]
        DI[Sensores<br/>porta / cerca]
    end
    subgraph Gateway["Gateway de borda (EG5120)"]
        COL[Coletor<br/>Python + Docker]
        BUF[(Fila offline<br/>SQLite)]
    end
    subgraph Nuvem
        MQTT[[Broker MQTT]]
        API[FastAPI<br/>regras de alerta]
        DB[(Banco)]
        UI[Dashboard]
    end
    INV -- Modbus --> COL
    DI -- entradas digitais --> COL
    COL --> BUF -- "MQTT QoS 1 (4G)" --> MQTT --> API --> DB
    API --> UI
```

| Componente | Pasta | O que faz |
|---|---|---|
| Simulador de inversor | `simulators/` | Servidor Modbus TCP com curva solar realista, nuvens, falhas e intrusões |
| Coletor de borda | `edge/` | Lê Modbus, detecta eventos, guarda em fila offline e publica no MQTT |
| API | `cloud/` | Ingestão MQTT, regras de alerta e API REST |
| Dashboard | `dashboard/` | Painel web (HTML + Chart.js), servido pela API em `/` |
| Código comum | `common/` | Mapa de registradores e modelo solar compartilhados |

## Rodando em 1 minuto

Pré-requisito: Docker com Docker Compose.

```bash
git clone https://github.com/SEU_USUARIO/usina-vigiada.git
cd usina-vigiada
cp .env.example .env
docker compose up --build
```

- Dashboard: <http://localhost:8000>
- Documentação da API: <http://localhost:8000/docs>

Por padrão o relógio simulado anda 10x mais rápido: um dia inteiro passa em 2,4 minutos.

### Simulando problemas

```bash
# Corte de cabo (string aberta): escreve o código 101 no registrador 10 do inversor
docker compose exec inverter-sim python -c "from pymodbus.client import ModbusTcpClient as C; c=C('localhost',port=5020); c.connect(); c.write_register(10,101)"

# Volta ao normal
docker compose exec inverter-sim python -c "from pymodbus.client import ModbusTcpClient as C; c=C('localhost',port=5020); c.connect(); c.write_register(10,0)"

# Queda de rede: para o broker por 30 s e veja a fila offline descarregar depois
docker compose stop mqtt && sleep 30 && docker compose start mqtt
docker compose logs edge | grep "fila offline"
```

Códigos de falha: `101` string aberta · `102` sobretemperatura · `103` perda de rede elétrica.

## Mapa Modbus

Holding registers (função 03):

| Reg | Campo | Escala | Unidade |
|---|---|---|---|
| 0 | status (0 standby, 1 gerando, 2 falha) | 1 | – |
| 1 | potência AC | 1 | W |
| 2 | tensão DC | 0,1 | V |
| 3 | tensão AC | 0,1 | V |
| 4 | temperatura (int16) | 0,1 | °C |
| 5–6 | energia do dia (uint32) | 1 | Wh |
| 7 | código de falha | 1 | – |
| 10 | *injeção de falha (só no simulador)* | 1 | – |

Discrete inputs: `0` porta do quadro · `1` cerca. Coils: `0` sirene · `1` refletor.

## Tópicos MQTT

| Tópico | Conteúdo |
|---|---|
| `usina/<site>/inverter/<device>/telemetry` | Leitura completa do inversor (JSON) |
| `usina/<site>/security/events` | `DOOR_OPEN`, `FENCE_BREACH` |
| `usina/<site>/gateway/status` | `online` / `offline` (retained + Last Will) |

## Desenvolvimento

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
pytest -v
ruff check .
```

O CI roda testes, lint e compila a imagem de borda para **amd64 e arm64** a cada push.

## Roadmap

- [x] **Fase 1** — Simulador Modbus, coletor de borda, MQTT, API, dashboard e fila offline
- [ ] **Fase 2** — TimescaleDB + Grafana e comparação "gerado vs. esperado"
- [ ] **Fase 3** — Alertas no Telegram/WhatsApp
- [ ] **Fase 4** — Visão computacional na borda (detecção de pessoa/veículo à noite)
- [ ] **Fase 5** — Acionamento de sirene e refletor pelas saídas digitais
- [ ] **Fase 6** — Hardening: MQTT com TLS + ACL, VPN, firewall, usuário sem root
- [ ] **Fase 7** — Rodando no hardware real (Robustel EG5120) com medições de desempenho

Detalhes em [docs/ROADMAP.md](docs/ROADMAP.md).

## Aviso

Configuração atual é de **desenvolvimento** (MQTT sem senha). Não exponha à internet antes da fase 6.
Projeto independente, sem vínculo com Robustel ou Albacore.

## Licença

[MIT](LICENSE)
