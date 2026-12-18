# Dashboard

Painel web do Usina Vigiada. Hoje é um único `index.html` (HTML + Chart.js) que consome a API REST
e é servido pela própria API em `http://localhost:8000`.

Parâmetros de URL: `?site=demo-01&minutes=5`.

Para evoluir para React/Vite ou Grafana, basta trabalhar nesta pasta: a API só precisa encontrar o `index.html`
(ou apontar `DASHBOARD_DIR` para a pasta de build).
