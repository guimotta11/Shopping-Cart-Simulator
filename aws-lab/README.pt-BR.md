[English](README.md) · **Português** · [Español](README.es.md)

# Laboratório de carrinho de compras serverless na AWS

```mermaid
flowchart LR
    Browser["Navegador"] --> CF["CloudFront"]
    CF -->|OAC| S3["S3 privado"]
    Browser -->|OAuth 2.0 + PKCE| Cognito["Cognito"]
    Browser -->|Token de acesso| API["API Gateway"]
    API --> Lambda["Lambda (Python)"]
    Lambda --> DB["DynamoDB"]
    API --> Logs["CloudWatch"]
    Lambda --> Logs
```

O CloudFront entrega o site responsivo de um bucket S3 privado por meio do controle de acesso à origem (OAC). O cliente público do Cognito usa o fluxo OAuth de código de autorização com PKCE, usuários criados pelo administrador e tokens de acesso de 15 minutos. O API Gateway valida o JWT, e a Lambda aceita tokens de acesso e usa o identificador do usuário autenticado como chave de partição do carrinho. As gravações alteram um produto específico e o servidor calcula os valores em centavos inteiros. A função possui permissões limitadas à tabela e ao seu grupo de logs. Os logs da API e da função expiram após sete dias. [OAC do CloudFront](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/private-content-restricting-access-to-s3.html) · [Autorizadores JWT](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-jwt-authorizer.html)

| Método | Rota | Operação |
|---|---|---|
| GET | `/cart` | Consultar catálogo, itens atuais e total |
| PUT | `/cart/{productId}` | Definir quantidade de 1 a 99 |
| DELETE | `/cart/{productId}` | Remover item |

O catálogo contém `keyboard`, `chair` e `headset`. As três rotas exigem um token de acesso válido do Cognito. Repetir uma operação PUT ou DELETE idêntica sobre o mesmo produto é idempotente. As leituras após gravações usam consistência forte.

## Pré-requisitos

- AWS CLI v2, AWS SAM CLI e Python 3.10+ com boto3. Execute `python -m pip install boto3`.
- Conta AWS de laboratório com permissões para implantar os recursos, incluindo funções IAM, CloudFront, Cognito, S3, API Gateway, Lambda, DynamoDB e CloudWatch.
- Sessão AWS CLI autenticada. Use a mesma região e perfil. Acrescente `--profile PROFILE_NAME` aos comandos do SAM, AWS CLI e scripts Python, se necessário.

Execute os exemplos em `aws-lab/`, na região `us-east-2`. Use um nome de stack em letras minúsculas por causa do domínio Cognito.

## Validar e implantar

```sh
python -m unittest discover -s tests -v
sam validate --lint --region us-east-2
sam deploy --guided --stack-name shopping-cart-lab --region us-east-2 --capabilities CAPABILITY_IAM
python publish_frontend.py --stack-name shopping-cart-lab --region us-east-2
aws cloudformation describe-stacks --stack-name shopping-cart-lab --region us-east-2 --query "Stacks[0].Outputs" --output table
```

A implantação usa `FrontendMode=cloudfront` por padrão. O script prepara o frontend e as imagens originais em `.site/`, envia os arquivos para o bucket privado, gera um arquivo de configuração com endpoints e identificador público do cliente de aplicativo e invalida o cache do CloudFront. As credenciais vêm da AWS CLI e são mantidas em memória.

Se a AWS bloquear a criação da distribuição por exigir a verificação da conta, contate o AWS Support. O modo local opcional cria o bucket privado, Cognito, API Gateway, Lambda, DynamoDB e CloudWatch e registra `http://localhost:8000/` como URL de retorno. Implante-o em uma stack separada.

```sh
sam deploy --guided --stack-name shopping-cart-local-lab --region us-east-2 --capabilities CAPABILITY_IAM --parameter-overrides FrontendMode=local
python publish_frontend.py --stack-name shopping-cart-local-lab --region us-east-2
python -m http.server 8000 --bind 127.0.0.1 --directory .site
```

## Testar o laboratório implantado

```sh
python cloud_test.py --stack-name shopping-cart-lab --region us-east-2
```

Use o nome da stack local quando testar esse modo. O script verifica bloqueio de acesso público ao S3, arquivos implantados, negação de acesso anônimo, entrega por CloudFront quando habilitado, CORS, rejeição de chamadas sem autenticação, autenticação Cognito, exigência de token de acesso, isolamento, persistência, cálculo de preços no servidor, validação e remoção de itens. Cria dois usuários aleatórios com senhas geradas, remove seus dados e contas ao final, aguarda a correlação de logs e métricas no CloudWatch e gera `test-evidence.json` sem tokens ou identificadores da conta.

Para testar no navegador, crie um usuário de demonstração no pool do Cognito pelo Console AWS com uma senha temporária. Acesse o endereço `SiteUrl` dos outputs, entre, conclua a troca de senha, adicione um produto, recarregue a página para verificar a persistência, remova o produto e saia. Exclua o usuário de demonstração e seus itens ao terminar.

## Validação na AWS

Em 29/12/2026 (UTC), a implantação completa em `us-east-2` passou nas **24 verificações automatizadas de integração** com `FrontendMode=cloudfront`. Um teste separado no navegador confirmou o login e a persistência do carrinho entre sessões.

| Serviço | Resultado observado |
|---|---|
| CloudFront e S3 privado | O CloudFront entregou o site e o arquivo `config.json` por HTTPS (HTTP 200). O bucket S3 armazenou sete arquivos e recusou o acesso anônimo (HTTP 403). |
| Cognito e API Gateway | Dois usuários de teste fizeram login e mantiveram carrinhos independentes. A API retornou HTTP 401 para requisições sem token ou com token inválido. A Lambda rejeitou um token de identidade com HTTP 403. |
| DynamoDB | Uma leitura com consistência forte confirmou dois teclados no carrinho do usuário autenticado. Após a remoção, o carrinho ficou vazio. |
| CloudWatch | Nos dois testes, o API Gateway registrou 25 requisições, incluindo três verificações prévias de CORS, cinco respostas 4xx esperadas e nenhuma resposta 5xx. As 20 invocações da Lambda corresponderam aos IDs das requisições da API, sem erros nem limitações de taxa. |

No navegador, fiz login pelo Cognito com o fluxo de código de autorização do OAuth 2.0 e PKCE (S256) e alterei a senha temporária. Adicionei dois teclados mecânicos, totalizando **R$ 1.300,00**. A quantidade e o total persistiram após recarregar a página e depois de sair e entrar novamente. Removi os teclados e recarreguei a página. O carrinho continuou vazio, com total de R$ 0,00.

Na execução automatizada, o CloudWatch registrou todos os 15 IDs de requisição acompanhados na API e os 13 IDs da Lambda. Os totais acima incluem o teste no navegador. Após a validação, removi os usuários e os dados de teste. O CloudFormation confirmou a exclusão da stack e dos 18 recursos, incluindo a distribuição e o bucket S3 privado. Também confirmei a exclusão do bucket de implantação.

[PR #1](https://github.com/guimotta11/Shopping-Cart-Simulator/pull/1) · [Verificações automatizadas](evidence/shopping-cart-cloudfront-evidence.json) · [Resultados do navegador e do CloudWatch](evidence/shopping-cart-pr1-validation.json) · [README do repositório](../README.pt-BR.md)

Em 22/12, as 22 verificações passaram com o frontend local enquanto a conta aguardava a verificação da AWS. [Evidências do modo local](evidence/2026-12-22.json)

## Remover recursos

Obtenha o output `FrontendBucket` da stack. Encerre o servidor HTTP local, caso usado. Esvazie o bucket implantado antes de remover a stack.

```sh
aws s3 rm s3://FRONTEND_BUCKET --recursive --region us-east-2
sam delete --stack-name shopping-cart-lab --region us-east-2
```

Substitua `FRONTEND_BUCKET` pelo output exato e use o nome da stack implantada. Aguarde o término da exclusão no CloudFormation. Remova qualquer bucket de empacotamento dedicado a este laboratório depois da exclusão de todas as stacks do laboratório. O CloudFront, se presente, pode levar alguns minutos para ser removido. A stack foi projetada sem recursos retidos.
