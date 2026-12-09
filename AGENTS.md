# AGENTS.md — Orga Ponto

Instruções permanentes para o Codex. Coloque este arquivo na raiz do projeto.

## O que é
Sistema de ponto eletrônico web (PWA) da Orga Tecnologia. Funcionário marca o ponto pelo celular (Android/iPhone, navegador) só com localização ativa e dentro da área da empresa. O admin acompanha, ajusta horários, aprova justificativas, vê o log de acessos e baixa o backup semanal.

## Stack (não trocar sem pedir)
- Python 3.14, Flask 3 (app factory + Blueprints) servindo uma **API JSON** em `/api/*`
- SQLAlchemy 2.0 (estilo tipado `Mapped[...]`) + Alembic (via Flask-Migrate)
- PostgreSQL 13 local em desenvolvimento (testes no banco `orga_ponto_teste`), Neon em produção (só muda `DATABASE_URL`)
- psycopg 3, Flask-Login, Flask-WTF (CSRF), Flask-Limiter, argon2-cffi para senhas
- openpyxl (Excel), reportlab (PDF), pytest para testes
- Front: **React (Vite, JavaScript/JSX) + React Router** em `frontend/`, CSS próprio (sem framework de UI). Fontes Roboto e Roboto Condensed (@fontsource, sem CDN).
  - Dev: `npm run dev` (Vite na 5173, faz proxy de `/api` para o Flask na 5000).
  - Produção: `npm run build` gera `frontend/dist`, servido pelo próprio Flask (mesma origem: cookie de sessão + CSRF no cabeçalho `X-CSRFToken`).

## Arquitetura MVC em camadas (obrigatório)
```
app/
  __init__.py          # create_app()
  config.py            # Config, DevConfig, ProdConfig (lê .env)
  extensions.py        # db, migrate, login_manager, csrf, limiter
  entities/            # modelos SQLAlchemy (somente dados, sem regra de negócio)
  repositories/        # ÚNICO lugar com queries ao banco
  services/            # regras de negócio (ponto, geofence, jornada, backup, auditoria)
  controllers/         # recebem a request, chamam services, devolvem JSON
  routes/              # Blueprints: registram URLs → funções dos controllers
  utils/               # cpf.py, datas.py, geo.py
migrations/
tests/
frontend/              # React (Vite)
  src/pages/           # telas (Login, EntradaOk, Hoje, ... e admin/)
  src/components/      # componentes reutilizáveis
  src/api.js           # fetch com CSRF; única porta de acesso à API
  public/              # logo, manifest.json, service-worker
```
Regras: controller nunca faz query; repository nunca tem regra de negócio; service nunca lê `request`; o React nunca decide regra de negócio (horário, distância, ordem): só mostra o que a API devolve.

## Identidade visual
- Azul-marinho `#263A4E`, azul `#334F6C`, fundo escuro `#0E1424`, dourado `#CEA06C`
- Fundo claro `#F3F5F8`, borda `#E3E7ED`, texto `#1B2533`, cinza `#87898F`
- Sucesso `#2E9E6B`, alerta `#C98A1B`, erro `#C8463D`, info `#2F6FB0`
- Títulos e números: Roboto Condensed bold. Texto: Roboto.
- As telas de referência estão em `docs/telas/tela-01.png` … `tela-13.png`. Siga-as.

## Regras de negócio que nunca podem ser quebradas
1. O horário da marcação vem SEMPRE do servidor, nunca do celular. Grave em `timestamptz` (UTC) e mostre em `America/Sao_Paulo`.
2. Marcação original nunca é editada nem apagada. Ajuste do admin vai para a tabela `ajustes` com valor antigo, novo, motivo, admin, data e IP.
3. Ordem do dia: ENTRADA → SAIDA_ALMOCO → VOLTA_ALMOCO → SAIDA. Não permitir pular nem repetir.
4. ENTRADA é criada automaticamente no login (CPF + senha) só se ainda não existir entrada no dia. As demais são manuais, com confirmação.
5. Sem localização, ou fora do raio da empresa, a marcação é bloqueada (e o bloqueio vai para o log). A distância é calculada no servidor (haversine).
6. Só o admin altera horários.
7. Toda ação relevante (login, falha de login, marcação, bloqueio, ajuste, aprovação, backup) grava em `audit_log`.
8. Jornada padrão: 08:00–17:40, almoço de 1h → 8h40 por dia, segunda a sexta. Deixar configurável por funcionário.
9. Tolerância (CLT art. 58 §1º): até 5 min por marcação, máx. 10 min no dia, não conta como atraso nem como extra.

## Convenções
- Código e nomes em português (ex.: `registrar_marcacao`, `MarcacaoRepository`).
- Type hints em tudo; funções pequenas; docstring curta nos services.
- Segredos só no `.env` (nunca commitar). Manter `.env.example` atualizado.
- Toda regra de negócio nova vem com teste em `tests/`.
- Rodar `pytest` antes de dar a tarefa por concluída.
