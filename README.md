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

## Surface v1.1 — catálogo e API única

Abra `surface.html` pelo preview local ou servidor estático. O painel usa a mesma lista de metadados, 15 fontes documentadas e uma amostra de 10 identificadores PNCP de uma consulta real (15 informados, primeira página). O catálogo não é uma lista de conectores ativos.

- Gateway local: `GET /surface/v1/query?resource=apis&q=PNCP`; recursos `apis`, `evidence`, `procurements`; filtros `q, scope, topic, state, source` e paginação. Índice SQLite em memória, materializado a partir do JSON público.
- `api/surface/registry.json`: registro de APIs com origem, documentação, acesso e limitações.
- `api/surface/snapshot.json`: resultado reduzido, sem dados brutos ou credenciais.
- `api/surface/openapi-local.json`: contrato dinâmico **local**; não confundir com OpenAPI da hospedagem estática.
- No GitHub Pages, sem runtime, os filtros operam no navegador e exportam JSON. A API dinâmica exige backend próprio.
- Adaptador PNCP: a recuperação por operador usa `python -m worker.pncp` com parâmetros explícitos, endpoint fixo, TLS verificado, janela de até 7 dias, primeira página de 10, sem redirects, tamanho limitado e arquivo bruto fora da árvore pública. O gateway não dispara requisições externas. Exemplo:
```bash
python -m worker.pncp --start 2026-12-01 --end 2026-12-01 --uf GO --municipality 5208707 --modality 8 --output /tmp/pncp-resposta-nova.json
python -m worker.preview --port 8765 --pncp-json /tmp/pncp-resposta-nova.json
```
- O importador não publica automaticamente. Resultados importados não provam execução ou regularidade. Preservar a separação entre prova de resposta, integridade, validação substantiva e autorização de publicação.

## Surface Agents v1.2 — piloto fechado de custo zero

O piloto autenticado é distinto do portal público. A API é local, persistente,
portável e não envia dados nem chaves a serviços de IA. Clientes executam seus
próprios agentes e usam uma credencial Surface para recuperar metadados.
Consulte [o guia do piloto](docs/PILOTO_SAAS.md) e o
[OpenAPI específico](api/surface/openapi-pilot.json). Não há deploy público,
cadastro de clientes reais ou MCP ativo. GitHub Actions é destinado a testes,
não à hospedagem contínua de um serviço SaaS.
