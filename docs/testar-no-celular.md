# Testar no celular (GPS exige HTTPS)

O celular só libera a localização para sites em **HTTPS**. No PC, `localhost` funciona sem isso.
Para testar no celular antes de publicar, use um túnel HTTPS gratuito da Cloudflare.

## 1. Instalar o cloudflared (uma vez)
```powershell
winget install --id Cloudflare.cloudflared
```
Feche e abra o terminal depois de instalar.

## 2. Subir o sistema (3 terminais)
```powershell
.\venv\Scripts\python.exe run.py
```
```powershell
cd frontend; npm run dev
```
```powershell
cloudflared tunnel --url http://localhost:5173
```
O último mostra um endereço `https://alguma-coisa.trycloudflare.com`. Abra-o no celular.

## 3. Observações
- O endereço muda toda vez que o túnel é reiniciado.
- Para o link de confirmação de e-mail abrir no celular, coloque esse endereço em `URL_BASE` no `.env`
  e reinicie o Flask.
- Para o log gravar o IP real do celular (e não o do túnel), use `IP_CABECALHO=CF-Connecting-IP` no `.env`.
  Só use essa opção quando o acesso for **exclusivamente** pelo túnel da Cloudflare.
- Teste dentro da loja: o raio é de 150 m e as coordenadas da sede ainda são aproximadas
  (ajuste fino no passo 13, na tela de locais).
