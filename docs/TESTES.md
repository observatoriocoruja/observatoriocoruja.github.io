# Registro de testes — 16/12/2026

- 28/28 testes unitários Python passaram: validação de URLs, domínio piloto, não execução de rede, IPs especiais, lista de destinos, redirects, resultados negativos, hash real de fixture, MIME e limites de bytes.
- 14/14 testes Node passaram: lógica JavaScript efetiva de triagem em VM (não simulação visual).
- 76 verificações locais adicionais passaram antes da tentativa de inicialização do Chromium: links/âncoras internos, arquivos OpenAPI/JSON por HTTP local, worker offline, rejeição de host privado e origem externa, hash de fixture, limite de corpo.
- Sintaxe JavaScript passou (node --check).
- Revisão visual e automação de interface em navegador: BLOQUEADA. O wrapper /usr/bin/chromium existe mas o executável interno está ausente; Playwright retornou TargetClosedError. O navegador remoto, consultando a porta local, retornou ERR_CONNECTION_REFUSED. Testes de desktop, mobile, interações, download do navegador, contraste renderizado e captura estão NÃO EXECUTADOS. O código do teste permanece disponível para nova execução em ambiente apropriado.
- Nenhuma consulta externa de investigação, nenhum teste de rede contra terceiros, nenhum deployment, nenhuma avaliação de segurança em produção.
- As funções de política para DNS e redirects foram testadas contra valores sintéticos; não há transporte remoto, portanto isso não comprova proteção SSRF em produção.

## Estado por capacidade

| Função | Estado |
|---|---|
| HTML/CSS, rotas locais, links e dados | Implementado; caminhos e arquivos testados; revisão visual bloqueada |
| Triagem de URL JavaScript | Implementada e lógica testada; UI end-to-end pendente |
| Download de relatório local e exemplo de hash | Implementado; interface não testada; fixture Python/HTTP testada |
| Catálogo JSON/CSV, OpenAPI e pesquisa | Arquivos/HTTP testados; filtro visual não testado |
| Worker Python offline | Implementado e testado localmente com fixture |
| Busca externa, fila durável, egress/pinning reais | Não implementado; não habilitar |
| MCP e Central Coruja | Propostos; sem integração |

## Surface v1.1 — 16/12/2026
- 51 testes Python aprovados (28 anteriores + 16 modelo/adapter + 7 HTTP local). 21 testes Node aprovados (14 anteriores + 7 Surface). O script de smoke verificou 104 links, âncoras, endpoints e comportamentos HTTP antes de falhar na abertura do Chromium; não somar indiscriminadamente verificações que podem se sobrepor.
- Chromium não possui binário executável no ambiente atual. A parte de renderização, desktop/mobile, navegação e exportação pela interface em navegador não foi executada. Script atualizado para reexecução futura.
- PNCP: primeira solicitação com tamanho 5 retornou HTTP 400 (mínimo 10). Corrigida para 10, consulta pública de Goiânia, 01/12/2026, modalidade 8, página 1 retornou HTTP 200, 15 registros informados, 10 recebidos. Resposta de 22.653 bytes, SHA-256 644fd485e216329baa9582f736518907e31737794dc66d91a47ae21d1f4ae23e. O adaptador operador Python executou a mesma consulta e retornou 10 registros com o mesmo hash. O snapshot mantém somente metadados mínimos dos 10 resultados; resposta bruta não foi incluída na árvore pública. Consulta, hash e limites estão no registry e snapshot.
- NÃO VALIDADO: exaustividade, autenticidade material de cada documento, regularidade/execução de compras, conectores externos restantes, serviço público dinâmico, QA visual em navegador, desempenho comercial.
