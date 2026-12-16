# Surface Agents — piloto fechado de custo zero (v1.2.0-dev)

Decisão: testar localmente e versionar no GitHub em branch separada, sem
assinatura, cobrança, cartão, IA contratada pelo Observatório ou deploy.
O portal de controle social permanece independente do backend comercial futuro.
A branch é pública; NÃO incluir credenciais, arquivos privados nem dados de clientes.

## Pipeline e responsabilidades

Fontes oficiais (acervo maior, fora do piloto) -> curadoria PET-V/CEPV ->
snapshot público versionado e índice menor -> consulta REST única -> agente
operado pelo cliente -> resultado com origem e limitações.
O cliente usa sua própria IA e sua própria conta de provedor; a Surface recebe
apenas sua chave Surface, nunca tokens de OpenAI, Anthropic ou outros modelos.
O catálogo de integrações não significa que todas estejam ativas. O piloto não
faz fetch externo, não coleta URLs arbitrárias e opera só com a amostra incluída.
A amostra não equivale a validação de regularidade de uma contratação.

## Executar no Ubuntu / Termux com Python 3.10+

No diretório raiz do projeto:

```bash
STATE="$HOME/.local/share/surface-pilot"
umask 077
mkdir -p "$STATE"
python3 -m pilot --db "$STATE/pilot.sqlite3" init
python3 -m pilot --db "$STATE/pilot.sqlite3" issue agent-demo --out "$STATE/agent.token"
python3 -m pilot --db "$STATE/pilot.sqlite3" serve
```

Em outro terminal, na raiz do projeto:

```bash
python3 -m pilot.client --key-file "$HOME/.local/share/surface-pilot/agent.token" --resource apis --q PNCP
```

A emissão usa arquivo novo (não sobrescreve). Para rotacionar, emita para o mesmo
cliente com outro nome de arquivo; a chave anterior perde validade. Para revogar:
`python3 -m pilot --db "$STATE/pilot.sqlite3" revoke agent-demo`.
O estado fica fora da árvore pública. Nunca publicar a chave, o SQLite, backups,
consultas privadas ou tokens em código, issues, logs, HTML ou Drive público.

Endpoints reais locais: GET /health, GET /surface/v1/capabilities,
GET /surface/v1/query (Bearer obrigatório) e GET /surface/v1/usage (Bearer
obrigatório). O OpenAPI é `api/surface/openapi-pilot.json`. Não há MCP ativo.
Cotas iniciais: cinco identidades de teste, 10 consultas/min/cliente,
100 consultas/dia/cliente e 500 consultas/dia total; UTC; somente metadados
públicos; chave com validade padrão de 7 dias. As consultas inválidas
autenticadas também contam; health, capabilities e usage não contam.
A CLI não registra o texto da chave ou dos pedidos HTTP.

## Portabilidade: não confundir preparo com migração validada

- Runtime Python padrão e WSGI sem SDK de fornecedor; SQLite persistente;
  JSON/OpenAPI. A implantação institucional pode substituir WSGI de dev por
  servidor adequado e o armazenamento por PostgreSQL através de adaptador.
- Dockerfile.pilot: receita de contêiner de desenvolvimento, ainda não verificada
  com Docker. Usar volume privado em /state, bind publicado em loopback.
- `python3 -m pilot --db "$STATE/pilot.sqlite3" export-public --out "$STATE/public.json"`
  exporta apenas registros públicos; `backup --out "$STATE/backup.sqlite3"`
  guarda estado privado, incluindo hashes e cotas. Proteger e verificar a
  restauração antes de migrar. O banco atual não será descartado.
- `migrations/postgres-pilot.sql` é esquema preliminar, não aplicado. Antes
  de migrar: implementar adaptador e importador, testar equivalência,
  transações atômicas de cotas e isolamento, backup/restauração e rollback.
- O contrato REST será mantido; MCP poderá ser um adaptador sobre o contrato,
  depois de validação de autenticação, permissões e limites.
- Antes de internet: TLS, autenticação e rate limiting de TODOS endpoints,
  logging minimizado, monitoramento, revisão de segurança, proteção de
  dados, avaliação de custos e autorização. Sem cadastro/autenticação GOV.BR
  ou integração com órgão público confirmados.

## Infraestrutura e decisões de custo

GitHub Actions, executores padrão em repositório público: gratuitos conforme
https://docs.github.com/en/actions/concepts/billing-and-usage .
CI tem limite de cinco minutos por execução e nenhuma etapa de deploy.
O GitHub Pages não é o servidor SaaS; manter eventual portal cidadão
não comercial separado, sem presumir que Pages seja permitido para SaaS.

Governo: o edital de credenciamento Nuvem de Governo 12/2026 descrito pelo
MGI em 11/12/2026 trata de contratação por órgãos SISP e credenciamento de
provedores institucionais, não hospedagem gratuita para desenvolvedor.
https://www.gov.br/gestao/pt-br/assuntos/central-de-compras/noticias/ministerio-da-gestao-divulgara-edital-de-credenciamento-para-a-nuvem-de-governo/

Goiás: Epicentro da IA, lançado em 02/12, prevê incubação, infraestrutura
computacional e fomento para startups selecionadas, inscrições até fevereiro
de 2027; elegibilidade do Observatório e acesso NÃO DETERMINADOS.
https://goias.gov.br/inovacao/governo-de-goias-lanca-edital-de-r-2-milhoes-para-incubacao-de-startups-de-inteligencia-artificial/

Gate de migração: aprovação de acesso institucional e condições de uso, custo,
localização/residência de dados, credenciais institucionais, exportação e
restauração verificadas, suíte de regressão e controle de custos.
Até então, orçamento incremental de serviços: R$ 0. Não contratar nada.
