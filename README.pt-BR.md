[English](README.md) · **Português** · [Español](README.es.md)

# Carrinho de compras serverless na AWS

[![Validação do laboratório AWS](https://github.com/guimotta11/Shopping-Cart-Simulator/actions/workflows/aws-lab.yml/badge.svg?event=pull_request)](https://github.com/guimotta11/Shopping-Cart-Simulator/actions/workflows/aws-lab.yml)

Este laboratório amplia o carrinho original em HTML e CSS com um carrinho pessoal armazenado no Amazon DynamoDB e uma API autenticada. O template AWS SAM define uma origem privada no Amazon S3, Amazon CloudFront, Amazon Cognito, API Gateway, AWS Lambda, DynamoDB e Amazon CloudWatch.

- Entre com o Cognito e altere quantidades ou remova produtos em uma interface responsiva.
- Persista o carrinho de cada usuário no DynamoDB. A Lambda calcula os preços e totais no servidor em centavos inteiros.
- Consulte os logs da API e da Lambda e execute testes de integração reproduzíveis com dois usuários isolados.

[Guia de arquitetura, implantação, testes e remoção](aws-lab/README.pt-BR.md)

## Resultados dos testes na AWS

Em 29/12/2026 (UTC), a implantação completa em `us-east-2` passou nas **24 verificações automatizadas de integração** com `FrontendMode=cloudfront`. Um teste separado no navegador confirmou o login e a persistência do carrinho entre sessões.

| Serviço | Resultado observado |
|---|---|
| CloudFront e S3 privado | O CloudFront entregou o site e o arquivo `config.json` por HTTPS (HTTP 200). O bucket S3 armazenou sete arquivos e recusou o acesso anônimo (HTTP 403). |
| Cognito e API Gateway | Dois usuários de teste fizeram login e mantiveram carrinhos independentes. A API retornou HTTP 401 para requisições sem token ou com token inválido. A Lambda rejeitou um token de identidade com HTTP 403. |
| DynamoDB | Uma leitura com consistência forte confirmou dois teclados no carrinho do usuário autenticado. Após a remoção, o carrinho ficou vazio. |
| CloudWatch | Nos dois testes, o API Gateway registrou 25 requisições, incluindo três verificações prévias de CORS, cinco respostas 4xx esperadas e nenhuma resposta 5xx. As 20 invocações da Lambda corresponderam aos IDs das requisições da API, sem erros nem limitações de taxa. |

No navegador, fiz login pelo Cognito com o fluxo de código de autorização do OAuth 2.0 e PKCE (S256) e alterei a senha temporária. Adicionei dois teclados mecânicos, totalizando **R$ 1.300,00**. A quantidade e o total persistiram após recarregar a página e depois de sair e entrar novamente. Removi os teclados e recarreguei a página. O carrinho continuou vazio, com total de R$ 0,00.

[PR #1](https://github.com/guimotta11/Shopping-Cart-Simulator/pull/1) · [Verificações automatizadas](aws-lab/evidence/shopping-cart-cloudfront-evidence.json) · [Resultados do navegador e do CloudWatch](aws-lab/evidence/shopping-cart-pr1-validation.json) · [Guia do laboratório](aws-lab/README.pt-BR.md)

Em 22/12, as 22 verificações passaram com o frontend local enquanto a conta aguardava a verificação da AWS. [Evidências do modo local](aws-lab/evidence/2026-12-22.json)

## Projeto original

O [carrinho em HTML](shopping-cart.html), a [folha de estilos](style.css) e as imagens originais foram preservados. O novo frontend em `aws-lab/frontend/` usa os mesmos três produtos e suas imagens. O laboratório simula um carrinho sem pagamentos ou pedidos reais.
