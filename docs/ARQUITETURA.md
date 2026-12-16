# Arquitetura Iceberg v1.0

1. Portal estático: navegação, formulário local, relatório e links. Nenhum POST originado pelo formulário.
2. Modo pesquisador: catálogo público, dados estáticos estruturados e OpenAPI. Informações idênticas para pessoas e IAs.
3. Worker separado: exclusivamente offline nesta versão; protocolo local de triagem e extração de fixture, com hashes. Client/worker não compartilham senhas ou sessões.
4. Futuro serviço de investigação: fila, autenticação ou credenciais temporárias para consulta de trabalhos, expurgo, orçamento, rede isolada, resolução fixada, lista de hosts e caminhos, limite de corpo e redirecionamentos, sanitização e revisão humana. Sem acesso a contas pessoais. API e MCP de escrita devem ser autorizadas separadamente. A produção depende de teste de egress e ameaça SSRF em ambiente controlado.
5. A Central Coruja privada não participa de nenhum caminho desta branch. Apenas adaptação futura por contratos mínimos e autorizados.
6. Informações públicas aprovadas e privadas separadas. Não fazer cloaking, nem atribuir a metadados ou hashes a validade de um fato.

## Surface v1.1 — porta única
Cliente navegador/IA → contrato Surface → roteamento por recurso lógico → índice SQLite/JSON reduzido → referências a fontes/origem. A tabela do registro de APIs atua como catálogo de conectores futuros; não é um proxy de URLs arbitrárias. A API unificada local consulta apis/evidence/procurements sob o mesmo contrato. O frontend estático faz filtro equivalente sobre snapshot. A interface não repassa pesquisas a órgãos e não expõe o banco maior, credenciais ou logs. A coleta pontual de PNCP por operador é independente do gateway, com destino fixo e normalização de campos mínimos. Outros conectores permanecem documentados, condicionados ou em verificação. Próximo gate: backend isolado, cotas, observabilidade, autenticação para operações não públicas, teste de disponibilidade e de segurança antes de habilitar coleta automatizada ou proxy. Nenhum acesso público à API dinâmica foi criado.
