[English](README.md) · **Português** · [Español](README.es.md)

# Carrinho de compras serverless na AWS

Este laboratório amplia o carrinho original em HTML e CSS com um carrinho pessoal armazenado no Amazon DynamoDB e uma API autenticada. O template AWS SAM define uma origem privada no Amazon S3, Amazon CloudFront, Amazon Cognito, API Gateway, AWS Lambda, DynamoDB e Amazon CloudWatch.

- Entre com o Cognito e altere quantidades ou remova produtos em uma interface responsiva.
- Persista o carrinho de cada usuário no DynamoDB. A Lambda calcula os preços e totais no servidor em centavos inteiros.
- Consulte os logs da API e da Lambda e execute testes de integração reproduzíveis com dois usuários isolados.

[Guia de arquitetura, implantação, testes e remoção](aws-lab/README.pt-BR.md)

## Resultados dos testes na AWS

Em 22/12/2026 (UTC), o template AWS SAM passou na validação e os 22 testes de integração passaram na região `us-east-2`.

| Resultado observado | Valor |
|---|---:|
| Arquivos do frontend enviados ao S3 privado | 7 |
| Requisição anônima ao S3 | HTTP 403 |
| Usuários de teste autenticados no Cognito | 2 |
| Requisições do API Gateway | 16 |
| Erros 4xx da API (rejeições intencionais nos testes) | 5 |
| Erros 5xx da API | 0 |
| Invocações Lambda | 13 |
| Erros / throttles da Lambda | 0 / 0 |
| IDs de requisição correspondentes entre API e Lambda | 13/13 |
| IDs de requisição encontrados nos logs da API | 15/15 |

Os testes confirmaram persistência no DynamoDB, isolamento de dados entre usuários, validação de entradas e cálculo de preços no servidor. A criação da distribuição CloudFront retornou HTTP 403 porque a AWS exige a verificação da conta. Os outros seis serviços foram implantados e testados com o frontend em modo local, incluindo a origem privada S3. A entrega pelo CloudFront e a autenticação OAuth no navegador ainda precisam de validação.

[Evidências dos testes](aws-lab/evidence/2026-12-22.json) · [Guia do laboratório](aws-lab/README.pt-BR.md)

## Projeto original

O [carrinho em HTML](shopping-cart.html), a [folha de estilos](style.css) e as imagens originais foram preservados. O novo frontend em `aws-lab/frontend/` usa os mesmos três produtos e suas imagens. O laboratório simula um carrinho sem pagamentos ou pedidos reais.
