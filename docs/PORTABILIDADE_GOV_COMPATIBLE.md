# Mapa de portabilidade — Surface Live

## Decisão

Priorizar a conclusão do piloto funcional. A migração para Nuvem de Governo/Nuvem Brasileira permanece uma hipótese real, mas não será transformada em dependência do cronograma atual.

## Camada estável

- contrato HTTP descrito em `openapi.json`;
- autenticação Bearer própria da Surface;
- modelo BYOAI: credenciais dos provedores de IA ficam com o cliente;
- esquema relacional e seed SQL reproduzíveis;
- respostas com proveniência e limites epistêmicos;
- testes de contrato independentes da interface pública;
- somente metadados públicos no piloto.

## Pontos de troca futura

| Cloudflare atual | Perfil governamental futuro | Ação necessária |
|---|---|---|
| Worker `fetch()` | contêiner OCI / runtime institucional | adaptar somente a entrada HTTP |
| binding `env.DB` | PostgreSQL ou serviço SQL credenciado | implementar adaptador de armazenamento |
| D1/SQLite | banco institucional | exportar esquema, dados e hashes |
| token Surface | OIDC/IAM institucional ou token Surface | manter interface de autenticação substituível |
| logs Workers | observabilidade institucional | preservar `request_id`, sem registrar consulta privada |
| `workers.dev` | domínio institucional | alterar configuração, não o contrato da API |

## Regra para não atrasar o piloto

Não implementar agora Kubernetes, OpenShift, PostgreSQL, Terraform ou CI governamental sem requisitos oficiais do ambiente de destino. Fazer isso antes do catálogo técnico do provedor seria especulação e retrabalho.

## Gatilhos para iniciar a migração

1. catálogo técnico oficial da Nuvem de Governo/Nuvem Brasileira disponível;
2. caminho de acesso para projeto, empresa ou parceria definido;
3. requisitos de runtime, banco, identidade, auditoria e contratação confirmados;
4. piloto Surface com demanda e métricas mínimas demonstradas;
5. autorização expressa para criar ambiente de homologação.

## Saída mínima já pronta

O `openapi.json`, o esquema SQL, o seed público, os hashes e os testes do Checkpoint 020 formam o núcleo do pacote de migração. A versão Cloudflare continua sendo o laboratório, não a arquitetura definitiva.
