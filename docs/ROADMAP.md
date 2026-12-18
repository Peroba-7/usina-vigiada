# Roadmap e plano de posts

Cada fase termina com um commit marcado (`git tag fase-N`) e um post no LinkedIn com print/GIF e link para a tag.

| Fase | Entrega | Post |
|---|---|---|
| 0 | — | O problema: usinas sem monitoramento, falhas invisíveis e furtos |
| 1 | Simulador + coletor + MQTT + API + dashboard + fila offline ✅ | "Um dia inteiro de usina em 2 minutos" (GIF do dashboard + teste de queda de rede) |
| 2 | TimescaleDB, Grafana, curva esperada vs. real | Como detectar perda de rendimento sem sensor extra |
| 3 | Alertas no Telegram | Do registrador Modbus ao celular em X segundos |
| 4 | YOLO leve na borda (CPU primeiro, NPU depois), só eventos sobem | Por que não mandar vídeo pela nuvem: custo de dados 4G medido |
| 5 | DO acionando sirene/refletor, regras locais que funcionam offline | Decisão na borda: o gateway age mesmo sem internet |
| 6 | TLS, ACL MQTT, VPN, containers sem root, varredura de portas | Auditoria de segurança do próprio projeto |
| 7 | Deploy no EG5120 real | Benchmarks: FPS, latência, RAM, consumo de dados |

## Regras para publicar

- Nunca subir `.env`, senhas, tokens ou chaves.
- Vídeos de teste da IA sem pessoas identificáveis (ou com rostos borrados).
- Conferir licença do modelo de visão antes da fase 4 (YOLO da Ultralytics é AGPL-3.0).
