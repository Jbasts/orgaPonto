# Orga Ponto: passo a passo com o Codex (VS Code)

Python MVC (Flask) + PostgreSQL local → Neon em produção.

---

## 0. Antes de começar (uma vez só)

### O que instalar
- Python 3.12 (marque "Add to PATH")
- PostgreSQL 16 local (guarde a senha do usuário `postgres`) e o pgAdmin, que vem junto
- Git
- VS Code com as extensões **Codex** (OpenAI) e **Python**

### Criar a pasta do projeto
```powershell
mkdir C:\projetos\orga-ponto
```
```powershell
cd C:\projetos\orga-ponto
```
```powershell
git init
```
```powershell
mkdir docs\telas
```

Copie para o projeto:
- `AGENTS.md` → raiz do projeto. O Codex lê esse arquivo sozinho em toda tarefa: ele traz a stack, as camadas, as cores e as regras.
- `telas\tela-01.png` … `tela-13.png` → `docs\telas\`
- `telas\telas-orga-ponto.html` → `docs\telas\` (é o protótipo com o CSS, e o Codex pode copiar as classes)
- O logo oficial (`logo.png` do site) → `app\static\img\logo.png`. Peça ao marketing a versão em SVG ou PNG grande. O do site é pequeno e branco.

### Criar o banco local
No pgAdmin (ou no `psql`): `CREATE DATABASE orga_ponto;`

### Como usar o Codex em cada passo
1. Abra o painel do Codex no VS Code.
2. Cole o prompt do passo. Quando o passo citar uma tela, **anexe a imagem** (`docs/telas/tela-XX.png`).
3. Revise o que ele mudou, rode o teste indicado e faça commit:
   ```powershell
   git add . ; git commit -m "passo X"
   ```
4. Um passo por vez. Se algo quebrar, peça "corrija o erro abaixo" e cole o erro.

---

## Passo 1: esqueleto do projeto

> Crie o esqueleto do projeto seguindo exatamente a arquitetura do AGENTS.md: `app/` com `__init__.py` (create_app), `config.py`, `extensions.py` e as pastas `entities`, `repositories`, `services`, `controllers`, `routes`, `templates`, `static`, `utils`, mais `migrations/` e `tests/`. Crie `requirements.txt` com Flask, Flask-SQLAlchemy, Flask-Migrate, Flask-Login, Flask-WTF, Flask-Limiter, psycopg[binary], argon2-cffi, python-dotenv, openpyxl, reportlab, waitress e pytest. Crie `.env.example` com `DATABASE_URL=postgresql+psycopg://postgres:SENHA@localhost:5432/orga_ponto`, `SECRET_KEY` e `TZ_EMPRESA=America/Sao_Paulo`, `.gitignore` (inclua .env e venv) e `run.py`. Faça uma rota `/health` que devolve `{"ok": true}` e testa a conexão com o banco.

Depois:
```powershell
python -m venv venv
```
```powershell
.\venv\Scripts\Activate.ps1
```
```powershell
pip install -r requirements.txt
```
```powershell
copy .env.example .env
```
Edite o `.env` com sua senha do Postgres e depois rode:
```powershell
python run.py
```
Abra http://localhost:5000/health.

---

## Passo 2: entidades e migrations

> Crie as entidades SQLAlchemy 2.0 em `app/entities/`, uma por arquivo:
> - `Funcionario`: id, nome, cpf (único, só dígitos), email, setor, senha_hash, perfil ("FUNCIONARIO" ou "ADMIN"), ativo, jornada_id, local_id, trocar_senha (bool), tentativas_login, bloqueado_ate, aceite_lgpd_em, criado_em.
> - `Jornada`: id, nome, entrada (time 08:00), saida_almoco (12:00), volta_almoco (13:00), saida (17:40), intervalo_min_minutos (60), dias_semana (ex.: "1,2,3,4,5"), tolerancia_marcacao_min (5), tolerancia_dia_min (10).
> - `Local`: id, nome, endereco, latitude, longitude, raio_metros (150), precisao_maxima_metros (100), ativo.
> - `Marcacao`: id, funcionario_id, tipo (enum ENTRADA, SAIDA_ALMOCO, VOLTA_ALMOCO, SAIDA), registrado_em (timestamptz, horário do servidor), data_referencia (date), latitude, longitude, precisao_metros, distancia_metros, dentro_area (bool), externo (bool), ip, user_agent, origem ("LOGIN_AUTOMATICO", "MANUAL" ou "AJUSTE_ADMIN"), hash_registro. Índice único em (funcionario_id, data_referencia, tipo).
> - `Ajuste`: id, marcacao_id (pode ser nulo quando o ajuste cria uma marcação que faltava), funcionario_id, data_referencia, tipo, horario_anterior, horario_novo, motivo, observacao, admin_id, ip, criado_em.
> - `Justificativa`: id, funcionario_id, data_referencia, tipo_marcacao (opcional), categoria (ESQUECIMENTO, ATESTADO, SERVICO_EXTERNO, PROBLEMA_APP, ATRASO, OUTRO), horario_sugerido, descricao, anexo_caminho, status (PENDENTE, APROVADA, RECUSADA), resposta_admin, admin_id, analisado_em, criado_em.
> - `Ocorrencia` (férias, atestado, folga, feriado): id, funcionario_id (nulo = todos), tipo, data_inicio, data_fim, abona_horas, descricao.
> - `AuditLog`: id, funcionario_id (nulo), cpf_tentado, evento, detalhe (JSONB), ip, user_agent, latitude, longitude, criado_em.
> - `Backup`: id, semana_iso ("2026-W50"), periodo_inicio, periodo_fim, gerado_em, admin_id, qtd_registros, sha256, nome_arquivo.
>
> Configure o Flask-Migrate e gere a primeira migration. Crie um comando `flask seed` que cria a jornada padrão, o local "Sede Petrópolis" e um admin com CPF e senha lidos do .env (`ADMIN_CPF`, `ADMIN_SENHA`), marcado com `trocar_senha=True`.

```powershell
flask db upgrade
```
```powershell
flask seed
```

---

## Passo 3: utils e regras puras (com testes)

> Em `app/utils/`: `cpf.py` (limpar, validar dígitos verificadores, mascarar como `***.456.789-**`), `geo.py` (haversine em metros) e `datas.py` (agora_utc, para_local, data_referencia no fuso da empresa, numero da semana ISO e início/fim da semana). Em `app/services/jornada_service.py`: calcular minutos trabalhados no dia, minutos previstos, saldo, atraso, tolerância da CLT (5 min por marcação, máx. 10 no dia), intervalo de almoço e banco de horas de um período. Funções puras, sem banco. Crie testes pytest cobrindo: CPF válido e inválido, distância conhecida, dia completo 07:58/12:00/13:00/17:42, atraso de 14 min, dia dentro da tolerância, falta de saída e almoço menor que 1h.

```powershell
pytest
```

---

## Passo 4: repositories

> Crie os repositories em `app/repositories/` (Funcionario, Marcacao, Ajuste, Justificativa, Local, Jornada, Ocorrencia, AuditLog, Backup), com apenas os métodos de acesso necessários: buscar_por_cpf, marcacoes_do_dia, marcacoes_do_periodo, ultima_marcacao_do_dia, criar, listar_pendentes, etc. Nenhuma regra de negócio aqui. Use a sessão de `extensions.db`.

---

## Passo 5: autenticação + entrada automática (tela 01, tela 03)

Anexe `tela-01.png` e `tela-03.png`.

> Implemente o login por CPF e senha:
> - `services/auth_service.py`: verificar senha com argon2; após 5 tentativas erradas, bloquear por 15 minutos; registrar tudo em AuditLog (LOGIN_OK, LOGIN_FALHA, CONTA_BLOQUEADA).
> - `services/ponto_service.py` → `registrar_entrada_automatica(funcionario, lat, lng, precisao, ip, user_agent)`: valida a localização (passo 6), cria a ENTRADA com origem LOGIN_AUTOMATICO **somente se ainda não existir entrada no dia**. Se já existir, só faz o login. Retorna o resultado para a tela de confirmação.
> - O formulário de login envia CPF, senha e latitude/longitude/precisão (capturadas pelo JS com `navigator.geolocation.getCurrentPosition`, `enableHighAccuracy: true`). Sem coordenadas, não deixa enviar e mostra a tela 02.
> - Admin (perfil ADMIN) entra pela mesma tela, mas vai para `/admin` e não registra ponto.
> - No primeiro acesso: obrigar a trocar a senha e aceitar o termo LGPD (texto sobre o uso da localização só no momento da marcação).
> - Use Flask-Login, CSRF em todos os forms e Flask-Limiter no POST de login (10 por minuto por IP).
> - Faça o layout mobile igual às imagens anexadas (`templates/base_mobile.html` + `login.html` + `entrada_ok.html`), com as cores e fontes do AGENTS.md. Pode reaproveitar o CSS de `docs/telas/telas-orga-ponto.html`.

---

## Passo 6: localização obrigatória + cerca virtual (tela 02, tela 13)

Anexe `tela-02.png`.

> Crie `services/geofence_service.py`: recebe lat, lng e precisão; busca o local do funcionário; calcula a distância com haversine **no servidor**; recusa se a precisão for maior que `precisao_maxima_metros` ou se a distância for maior que `raio_metros`. Toda recusa grava AuditLog `MARCACAO_BLOQUEADA_FORA_AREA` ou `SEM_LOCALIZACAO`. Crie `static/js/localizacao.js`, que pede a permissão, trata os erros (negado, indisponível, timeout) e mostra a tela 02 com instruções para Android e iPhone e o botão "Tentar novamente". O botão "Estou fora da empresa (serviço externo)" leva para uma justificativa do tipo SERVICO_EXTERNO, sem marcar ponto direto.

**Importante:** celular só libera GPS para site **HTTPS**. No PC, `localhost` funciona. Para testar no celular antes de subir, use um túnel HTTPS (ex.: `cloudflared tunnel --url http://localhost:5000`).

---

## Passo 7: tela "Meu dia" e marcações manuais (tela 04, tela 05)

Anexe `tela-04.png` e `tela-05.png`.

> Implemente a home do funcionário (`/`): cabeçalho com nome, horas trabalhadas hoje, barra de progresso da jornada e banco de horas; card destacado com a **próxima marcação** permitida; linha do tempo com as 4 marcações (entrada marcada como "automática"); botão "Justificar um ponto"; tab bar (Hoje, Histórico, Justificativas, Perfil). Ao tocar em marcar, abra a folha de confirmação da tela 05 com o mapa simples, a distância e o tempo de intervalo. No backend, `ponto_service.registrar_marcacao(tipo, ...)` valida: ordem correta, sem repetir, localização dentro da área, e avisa (sem bloquear) se o almoço tiver menos de 1h. O horário é do servidor. Gere `hash_registro` = SHA-256 de (funcionario_id, tipo, registrado_em, hash da marcação anterior) para formar uma cadeia à prova de adulteração.

---

## Passo 8: histórico e justificativas do funcionário (tela 06, tela 07)

Anexe `tela-06.png` e `tela-07.png`.

> Tela de histórico com filtros Semana, Mês e Período, cards de trabalhado/previsto/saldo e a lista por dia com status (OK, Atraso, Falta saída, Ajustado, Abonado). Dia ajustado mostra `*` e, ao tocar, o motivo do admin. Tela de nova justificativa: dia, categoria em botões, horário sugerido, descrição e anexo opcional (foto ou PDF, até 5 MB, salvo fora de `static/` e servido só para o dono e o admin). Lista "Minhas justificativas" com o status. O funcionário NÃO pode alterar horários.

---

## Passo 9: painel do admin (tela 08)

Anexe `tela-08.png`.

> Crie o layout admin (`base_admin.html`) com a sidebar da imagem e proteja tudo em `/admin` com um decorator `@admin_obrigatorio`. Painel do dia: KPIs (presentes agora, no almoço, atrasos, sem marcação, justificativas pendentes), tabela de marcações de hoje com filtro por setor e exportação, mapa simples de onde marcaram e alertas (sem entrada até 08:15, tentativas fora da área, backup atrasado). Atualize os KPIs a cada 60 s via fetch em `/admin/api/resumo-dia`.

---

## Passo 10: espelho de ponto e ajuste auditado (tela 09)

Anexe `tela-09.png`.

> Espelho de ponto por funcionário e mês: tabela dia a dia com as 4 marcações, trabalhado, saldo e ocorrência; exportar PDF (reportlab) e Excel (openpyxl). O botão "Ajustar" abre o modal da imagem: escolher a marcação, mostrar o horário original, informar o novo horário, o motivo (lista) e a observação obrigatória. `ajuste_service.ajustar(...)` nunca altera a marcação original: grava em `Ajuste`, e o horário efetivo do dia passa a ser o do ajuste mais recente. Grava AuditLog AJUSTE_ADMIN e notifica o funcionário (aviso na home dele). Admin também lança ocorrências: férias, atestado, folga e feriado.

---

## Passo 11: análise de justificativas (tela 10)

Anexe `tela-10.png`.

> Tela de justificativas com abas Pendentes, Aprovadas e Recusadas, lista à esquerda e detalhe à direita (dados, descrição, marcações do dia, anexo). Aprovar pode lançar automaticamente o horário sugerido como Ajuste auditado (checkbox). Recusar exige resposta. Atualize o badge da sidebar.

---

## Passo 12: backup semanal (tela 11)

Anexe `tela-11.png`.

> Crie `services/backup_service.py`, que gera em memória um `.zip` da semana ISO escolhida com: `marcacoes.csv`, `ajustes.csv`, `justificativas.csv`, `funcionarios.csv` (sem senha), `espelho_semana.pdf`, `dados.json` (tudo junto) e `MANIFEST.txt` com o SHA-256 de cada arquivo. Nome: `orga-ponto_2026-S50.zip`. A rota `/admin/backup/semana/<ano>/<semana>` devolve o arquivo como download (`Content-Disposition: attachment`) e grava a linha na tabela Backup + AuditLog. No front, use `window.showSaveFilePicker` quando existir (Chrome/Edge no PC), para o admin escolher direto o HD externo ou o pendrive; senão, faça o download normal. Tela com o card da semana atual, as opções "Onde salvar", o histórico (baixar de novo / gerar agora para semanas pendentes) e o botão "Backup completo (todo o período)". Mostre um alerta no painel se o backup da semana anterior não foi gerado até sexta às 17:00.

Dica: no Chrome/Edge do PC do admin, ative **Configurações › Downloads › "Perguntar onde salvar cada arquivo"**. Assim o "Salvar como" sempre abre e dá para escolher o pendrive ou o HD.

Extra recomendado: um script `scripts/backup_completo.ps1` que roda `pg_dump` contra o Neon e salva um `.sql` com data no nome. Ele serve para restaurar o banco inteiro se precisar.

---

## Passo 13: log de acessos (tela 12) e locais (tela 13)

Anexe `tela-12.png` e `tela-13.png`.

> Tela de log de acessos com KPIs do dia, filtros (data, funcionário, tipo de evento), tabela paginada e exportação CSV. Mascarar o CPF em tentativas de login. Tela de locais permitidos: cadastrar local com latitude, longitude, raio e precisão máxima, o botão "Usar minha localização atual" e os switches de regras (exigir localização, bloquear fora do raio, permitir externo com justificativa, tolerância). Também o CRUD de funcionários (criar, editar, desativar, resetar senha) e de jornadas e feriados.

---

## Passo 14: PWA (instalar no celular)

> Transforme a área do funcionário em PWA: `manifest.json` (nome "Orga Ponto", cores #0E1424 / #CEA06C, ícones 192 e 512 gerados a partir do logo), `service-worker.js` com cache só dos arquivos estáticos (nunca cachear as rotas de marcação) e as meta tags para iPhone (`apple-mobile-web-app-capable`, `apple-touch-icon`). Página offline simples dizendo que é preciso internet para marcar.

Android: Chrome › menu › "Instalar app". iPhone: Safari › Compartilhar › "Adicionar à Tela de Início".

---

## Passo 15: segurança e revisão final

> Revise o projeto inteiro: cookies de sessão `Secure`, `HttpOnly` e `SameSite=Lax` em produção; cabeçalhos de segurança; CSRF em todos os POST; nenhum controller com query direta; nenhum horário vindo do cliente; testes do ponto_service (ordem, duplicidade, fora da área, entrada automática só uma vez), do ajuste_service (original preservado) e do backup_service (zip com manifest correto). Rode o pytest e corrija o que falhar.

---

## Passo 16: subir para produção (Neon + hospedagem)

1. **Neon:** crie a conta e o projeto na região mais próxima (ex.: São Paulo, se houver) e copie a *connection string* (pooled). Troque o prefixo para `postgresql+psycopg://` e mantenha `?sslmode=require`.
2. No `.env` de produção, coloque `DATABASE_URL` = string do Neon, um `SECRET_KEY` novo e forte e `FLASK_ENV=production`.
3. Rode as migrations no Neon:
   ```powershell
   flask db upgrade
   ```
   ```powershell
   flask seed
   ```
4. **Onde rodar o Python** (o banco já fica no Neon):
   - **Opção A, o servidor antigo da empresa:** o app é leve (Flask + waitress roda até em máquina modesta). O banco fica fora, no Neon. Precisa de HTTPS: use um Cloudflare Tunnel apontando para um subdomínio (ex.: `ponto.orgatecnologia.com.br`), sem abrir porta no roteador.
   - **Opção B, hospedagem grátis (ex.: Render):** conecte o repositório do GitHub e use o start command `waitress-serve --port=$PORT run:app`. Nos planos grátis o app "dorme" sem uso e o primeiro acesso do dia demora para acordar. Isso atrapalha justamente às 08:00. Um ping agendado às 07:45 resolve, ou use a opção A.
5. Os limites do plano grátis do Neon (armazenamento, horas de computação) mudam de tempos em tempos. Confira no site deles. Para ~20 funcionários, o volume de pontos é minúsculo (poucos MB por ano). Os anexos de justificativa é que pesam: guarde só as imagens comprimidas, ou mova os anexos para um storage separado.

---

## Ideias incluídas (todas viraram telas ou passos)
- Cerca virtual com raio e precisão mínima do GPS, com bloqueio e log de tentativas fora da área
- Horário sempre do servidor e cadeia de hash nas marcações (prova contra adulteração)
- Entrada automática no login sem duplicar no mesmo dia
- Tolerância da CLT (5/10 min), atraso, falta de marcação e banco de horas
- Confirmação antes de cada marcação manual e aviso de almoço menor que 1h
- Ajuste do admin sem apagar o original, com motivo, IP e notificação ao funcionário
- Justificativas com categoria, horário sugerido e anexo, e aprovação que já lança o ajuste
- Ocorrências: férias, atestado, folga e feriado (abonam horas)
- Painel ao vivo, alertas (sem entrada às 08:15, fora da área, backup atrasado)
- Log completo de acessos e auditoria exportável
- Backup semanal .zip (CSV + PDF + JSON + SHA-256), com escolha de HD/pendrive, histórico e lembrete, mais o `pg_dump` completo
- Primeiro acesso: troca de senha e aceite LGPD; bloqueio após 5 senhas erradas
- PWA instalável em Android e iPhone

## Para você decidir depois
- **Comprovante de marcação:** ficou de fora das telas, como você pediu. Opções: (a) comprovante na tela + PDF no histórico com o `hash_registro`; (b) envio por e-mail a cada marcação; (c) QR code que valida o hash numa página pública. Atenção: a **Portaria MTP 671/2021** (ponto eletrônico por programa, REP-P) exige comprovante ao trabalhador e arquivos fiscais (AFD/AEJ). Se a empresa for usar este sistema como o controle de ponto oficial, vale conferir com o contador ou o jurídico o que precisa entrar.
- **Selfie na marcação:** reforça contra "um bate o ponto do outro", mas aumenta os dados pessoais guardados (LGPD) e o armazenamento.
- **GPS falso:** pelo navegador não dá para detectar 100%. A precisão mínima, o IP e o log ajudam a identificar abusos.
