# Arquitetura Iceberg v1.0

1. Portal estático: navegação, formulário local, relatório e links. Nenhum POST originado pelo formulário.
2. Modo pesquisador: catálogo público, dados estáticos estruturados e OpenAPI. Informações idênticas para pessoas e IAs.
3. Worker separado: exclusivamente offline nesta versão; protocolo local de triagem e extração de fixture, com hashes. Client/worker não compartilham senhas ou sessões.
4. Futuro serviço de investigação: fila, autenticação ou credenciais temporárias para consulta de trabalhos, expurgo, orçamento, rede isolada, resolução fixada, lista de hosts e caminhos, limite de corpo e redirecionamentos, sanitização e revisão humana. Sem acesso a contas pessoais. API e MCP de escrita devem ser autorizadas separadamente. A produção depende de teste de egress e ameaça SSRF em ambiente controlado.
5. A Central Coruja privada não participa de nenhum caminho desta branch. Apenas adaptação futura por contratos mínimos e autorizados.
6. Informações públicas aprovadas e privadas separadas. Não fazer cloaking, nem atribuir a metadados ou hashes a validade de um fato.
