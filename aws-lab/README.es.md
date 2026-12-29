[English](README.md) · [Português](README.pt-BR.md) · **Español**

# Laboratorio de carrito de compras serverless en AWS

```mermaid
flowchart LR
    Browser["Navegador"] --> CF["CloudFront"]
    CF -->|OAC| S3["S3 privado"]
    Browser -->|OAuth 2.0 + PKCE| Cognito["Cognito"]
    Browser -->|Token de acceso| API["API Gateway"]
    API --> Lambda["Lambda (Python)"]
    Lambda --> DB["DynamoDB"]
    API --> Logs["CloudWatch"]
    Lambda --> Logs
```

CloudFront distribuye el sitio adaptable desde un bucket S3 privado mediante el control de acceso al origen (OAC). El cliente público de Cognito usa el flujo OAuth de código de autorización con PKCE, usuarios creados por el administrador y tokens de acceso de 15 minutos. API Gateway valida el JWT y Lambda acepta tokens de acceso y usa el identificador del usuario autenticado como clave de partición del carrito. Cada escritura afecta un producto específico y el servidor calcula los totales en centavos enteros. El rol de Lambda tiene permisos limitados a la tabla y su grupo de registros. Los registros de la API y la función caducan después de siete días. [OAC de CloudFront](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/private-content-restricting-access-to-s3.html) · [Autorizadores JWT](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-jwt-authorizer.html)

| Método | Ruta | Operación |
|---|---|---|
| GET | `/cart` | Consultar catálogo, elementos actuales y total |
| PUT | `/cart/{productId}` | Establecer cantidad de 1 a 99 |
| DELETE | `/cart/{productId}` | Eliminar producto |

El catálogo contiene `keyboard`, `chair` y `headset`. Las tres rutas requieren un token de acceso válido de Cognito. Repetir una operación PUT o DELETE idéntica sobre el mismo producto es idempotente. Las lecturas posteriores a escrituras usan consistencia fuerte.

## Requisitos previos

- AWS CLI v2, AWS SAM CLI y Python 3.10+ con boto3. Ejecuta `python -m pip install boto3`.
- Cuenta de laboratorio AWS con permisos para implementar los recursos, incluidos roles IAM, CloudFront, Cognito, S3, API Gateway, Lambda, DynamoDB y CloudWatch.
- Sesión autenticada de AWS CLI. Usa la misma región y perfil. Añade `--profile PROFILE_NAME` a los comandos SAM, AWS CLI y scripts Python si es necesario.

Ejecuta los ejemplos en `aws-lab/`, en la región `us-east-2`. Usa un nombre de pila en minúsculas para el dominio de Cognito.

## Validar e implementar

```sh
python -m unittest discover -s tests -v
sam validate --lint --region us-east-2
sam deploy --guided --stack-name shopping-cart-lab --region us-east-2 --capabilities CAPABILITY_IAM
python publish_frontend.py --stack-name shopping-cart-lab --region us-east-2
aws cloudformation describe-stacks --stack-name shopping-cart-lab --region us-east-2 --query "Stacks[0].Outputs" --output table
```

La implementación usa `FrontendMode=cloudfront` por defecto. El script prepara el frontend y las imágenes originales en `.site/`, sube los archivos al bucket privado, genera un archivo de configuración con los endpoints e identificador público del cliente de aplicación e invalida la caché de CloudFront. Obtiene las credenciales de AWS CLI en memoria.

Si AWS impide crear la distribución debido a la verificación de la cuenta, contacta con AWS Support. El modo local opcional crea el bucket privado, Cognito, API Gateway, Lambda, DynamoDB y CloudWatch y registra `http://localhost:8000/` como URL de retorno. Implementa este modo en una pila independiente.

```sh
sam deploy --guided --stack-name shopping-cart-local-lab --region us-east-2 --capabilities CAPABILITY_IAM --parameter-overrides FrontendMode=local
python publish_frontend.py --stack-name shopping-cart-local-lab --region us-east-2
python -m http.server 8000 --bind 127.0.0.1 --directory .site
```

## Probar el laboratorio implementado

```sh
python cloud_test.py --stack-name shopping-cart-lab --region us-east-2
```

Usa el nombre de la pila local para probar ese modo. El script verifica el bloqueo de acceso público a S3, archivos implementados, denegación de acceso anónimo, entrega por CloudFront cuando está habilitado, CORS, rechazo de solicitudes sin autenticación, autenticación Cognito, exigencia de tokens de acceso, aislamiento, persistencia, cálculo de precios en el servidor, validación y eliminación de productos. Crea dos usuarios aleatorios con contraseñas generadas, elimina sus datos y cuentas al finalizar, espera los registros y métricas de CloudWatch y genera `test-evidence.json` sin tokens ni identificadores de cuenta.

Para probar desde el navegador, crea un usuario de demostración en el grupo de usuarios de Cognito desde la consola AWS con una contraseña temporal. Accede a `SiteUrl` en las salidas de la pila, inicia sesión, completa el cambio de contraseña, añade un producto, recarga para comprobar la persistencia, elimina el producto y cierra sesión. Elimina el usuario de demostración y sus productos al terminar.

## Validación en AWS

El 29/12/2026 (UTC), el despliegue completo en `us-east-2` superó las **24 comprobaciones automatizadas de integración** con `FrontendMode=cloudfront`. Una prueba adicional en el navegador confirmó el inicio de sesión y la persistencia del carrito entre sesiones.

| Servicio | Resultado observado |
|---|---|
| CloudFront y S3 privado | CloudFront sirvió el sitio y el archivo `config.json` por HTTPS (HTTP 200). El bucket de S3 almacenó siete archivos y denegó el acceso anónimo (HTTP 403). |
| Cognito y API Gateway | Dos usuarios de prueba iniciaron sesión y mantuvieron carritos independientes. La API devolvió HTTP 401 para solicitudes sin token o con un token inválido. Lambda rechazó un token de identidad con HTTP 403. |
| DynamoDB | Una lectura con consistencia fuerte confirmó dos teclados en el carrito del usuario autenticado. Tras eliminar los artículos, el carrito quedó vacío. |
| CloudWatch | En ambas pruebas, API Gateway registró 25 solicitudes, incluidas tres solicitudes preliminares de CORS, cinco respuestas 4xx esperadas y ninguna respuesta 5xx. Las 20 invocaciones de Lambda coincidieron con los identificadores de las solicitudes de la API, sin errores ni limitaciones de tasa. |

En el navegador, inicié sesión con Cognito mediante el flujo de código de autorización de OAuth 2.0 con PKCE (S256) y cambié la contraseña temporal. Añadí dos teclados mecánicos por un total de **R$ 1.300,00**. La cantidad y el total se mantuvieron al recargar la página y al cerrar la sesión y volver a iniciarla. Eliminé los teclados y recargué la página. El carrito seguía vacío y el total era de R$ 0,00.

En la ejecución automatizada, CloudWatch registró los 15 identificadores de solicitud de la API que se rastrearon y los 13 de Lambda. Los totales anteriores incluyen la prueba en el navegador. Al terminar, eliminé los usuarios y los datos de prueba. CloudFormation confirmó la eliminación de la pila y de los 18 recursos, incluida la distribución y el bucket privado de S3. También verifiqué la eliminación del bucket de despliegue.

[PR #1](https://github.com/guimotta11/Shopping-Cart-Simulator/pull/1) · [Comprobaciones automatizadas](evidence/shopping-cart-cloudfront-evidence.json) · [Resultados del navegador y de CloudWatch](evidence/shopping-cart-pr1-validation.json) · [README del repositorio](../README.es.md)

El 22/12, las 22 comprobaciones se completaron correctamente con el frontend local mientras la cuenta esperaba la verificación de AWS. [Evidencias del modo local](evidence/2026-12-22.json)

## Eliminar los recursos

Obtén el valor de salida `FrontendBucket` de la pila. Detén el servidor HTTP local si lo usaste. Vacía el bucket desplegado antes de eliminar la pila.

```sh
aws s3 rm s3://FRONTEND_BUCKET --recursive --region us-east-2
sam delete --stack-name shopping-cart-lab --region us-east-2
```

Sustituye `FRONTEND_BUCKET` por el valor exacto de la salida y usa el nombre de la pila implementada. Espera a que CloudFormation termine la eliminación. Elimina cualquier bucket de empaquetado dedicado a este laboratorio después de eliminar todas las pilas del laboratorio. CloudFront, si existe, puede tardar varios minutos en eliminarse. La pila se diseñó sin recursos retenidos.
