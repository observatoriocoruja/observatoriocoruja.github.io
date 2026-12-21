# Lote PNCP reproduzível

O portal estático, a importação e o servidor de consultas têm ciclos independentes. A entrada deste teste é o arquivo bruto já arquivado; a saída é um relatório JSON com hashes e campos permitidos. O teste usa Python e SQLite locais, sem API externa ou credenciais de hospedagem. Usa o esquema SQL versionado do piloto para que a verificação possa ser repetida fora da Cloudflare.

```sh
python3 -m worker.pncp_replay \
  --raw /caminho/privado/arquivo-bruto.json \
  --expected-sha256 <sha256-do-checkpoint>
```

O padrão usa `api/surface/snapshot.json` como versão esperada. Para conferir outro lote com seu recorte já versionado, informe `--snapshot`. O arquivo bruto fica fora da árvore do projeto. O relatório leva somente o identificador, a UF, o município, a data e o hash por registro. A tabela SQLite existe somente durante o teste.

| Responsabilidade CEPV/PET-V | Verificação nesta etapa |
|---|---|
| Sherlock, origem | SHA-256 confrontado com a referência arquivada. A identidade da fonte vem do registro de coleta. |
| Macaco, transformação | Normalizador existente e comparação dos campos permitidos com o snapshot. |
| Galinha, divergência | Rejeição de IDs duplicados ou projeção divergente. Segunda importação deve alterar zero linhas. |
| Coruja, decisão | Relatório dos checks e revisão editorial humana pendente. |

**Limites.** Isso prova que o lote arquivado pode ser conferido e reimportado sem duplicação em SQLite local. A aplicação em D1, a atualização ao vivo, a validação editorial e a medição comparativa de desempenho são etapas próprias. O relatório não prova execução de compra, pagamento nem regularidade.

## Trocar de servidor

- O domínio público é configuração de DNS e hospedagem do portal, sem dependência do endereço do Worker.
- Preserve a especificação OpenAPI, o snapshot JSON, o esquema, o hash do bruto e os testes de contrato.
- No novo ambiente, execute o mesmo replay sobre o bruto de referência. Só depois teste o contrato HTTP e o adaptador de banco do destino. A migração para outro motor de banco requer paridade própria.
- O arquivo bruto, os segredos e o conteúdo de revisão privada não entram no Git público.
