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
