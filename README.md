# Observatório da Coruja — Portal Iceberg v1.0 (desenvolvimento)

Esta branch é uma proposta de desenvolvimento. Não representa deploy, serviço operativo de investigação remota ou aprovação editorial. A página original permanece preservada em main até autorização de publicação.

## Executar localmente

```bash
python -m worker.preview --port 8765
```

Abra http://127.0.0.1:8765/. O portal estático pode ser servido também por python -m http.server com bind local. JavaScript não envia campos de formulário para servidor; a demonstração calcula hash de fixture sintética e exporta JSON. A página pesquisa.html apresenta os mesmos dados públicos para humanos e agentes. As rotas api/v1/*.json são arquivos estáticos de leitura. A especificação OpenAPI descreve apenas essas rotas.

O servidor de preview é estritamente local, separado do frontend estático, e possui POST /local-api/v1/triage e /local-api/v1/fixture para ensaios offline. Ele não deve ser exposto na internet. Não acessa DNS nem sites externos. Nenhum serviço pago, MCP, fila persistente ou integração privada existe nesta versão.

## Testes

```bash
python -m unittest discover -s tests -v
node --test tests/test_browser_logic.cjs
python tests/browser_check.py
```

O terceiro script verifica links e endpoints locais e, se Chromium e Playwright estiverem disponíveis, tenta executar testes de UI e capturas. Resultados e limites em docs/TESTES.md.

## Governança

- Escopo piloto proposto: raiz HTTPS do portal original; outros endereços são triados sem coleta, não descartados como inexistentes.
- O acervo tem apenas informação de fonte pública; o recurso visual é uma versão WebP da imagem institucional aprovada para perfil, derivada de pixels sem metadados.
- Antes de qualquer coleta externa: aprovação de arquitetura, allowlist, isolamento e política egress, DNS pinning, redirects validados, limites, controles de custo e privacidade, revisão de segurança e autorização de produção. Não usar navegador autenticado nem Central Coruja como proxy.
- Não coletar dados pessoais; não publicar materiais privados; não conceder acesso ao motor ou log interno.
- Nenhuma conclusão factual automática emitida sem evidência. Fixture explicitamente sintética.
- Sem dependências remotas para renderização. Sem serviços pagos autorizados nesta fase.
