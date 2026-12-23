[English](README.md) · [Português](README.pt-BR.md) · **Español**

# Carrito de compras serverless en AWS

Este laboratorio amplía el carrito original en HTML y CSS con un carrito personal almacenado en Amazon DynamoDB y una API autenticada. La plantilla AWS SAM define un origen privado en Amazon S3, Amazon CloudFront, Amazon Cognito, API Gateway, AWS Lambda, DynamoDB y Amazon CloudWatch.

- Inicia sesión con Cognito y modifica las cantidades o elimina productos en una interfaz adaptable.
- Guarda el carrito de cada usuario en DynamoDB. Lambda calcula los precios y totales en el servidor en unidades enteras de centavos.
- Consulta los registros de la API y Lambda y ejecuta pruebas de integración reproducibles con dos usuarios aislados.

[Guía de arquitectura, implementación, pruebas y eliminación](aws-lab/README.es.md)

## Resultados de las pruebas en AWS

El 22/12/2026 (UTC), la plantilla AWS SAM pasó la validación y las 22 comprobaciones de integración se completaron correctamente en `us-east-2`.

| Resultado observado | Valor |
|---|---:|
| Archivos del frontend subidos a S3 privado | 7 |
| Solicitud anónima a S3 | HTTP 403 |
| Usuarios de prueba autenticados en Cognito | 2 |
| Solicitudes de API Gateway | 16 |
| Errores 4xx de la API (rechazos intencionados en las pruebas) | 5 |
| Errores 5xx de la API | 0 |
| Invocaciones Lambda | 13 |
| Errores / limitaciones de Lambda | 0 / 0 |
| Identificadores de solicitud correlacionados entre API y Lambda | 13/13 |
| Identificadores de solicitud encontrados en los registros de la API | 15/15 |

Las pruebas confirmaron la persistencia en DynamoDB, el aislamiento de datos entre usuarios, la validación de entradas y el cálculo de precios en el servidor. La creación de la distribución de CloudFront devolvió HTTP 403 debido al requisito de verificación de la cuenta de AWS. Los otros seis servicios se implementaron y probaron con el frontend en modo local, incluido el origen privado S3. La distribución por CloudFront y la autenticación OAuth en el navegador siguen pendientes de validación.

[Evidencias de las pruebas](aws-lab/evidence/2026-12-22.json) · [Guía del laboratorio](aws-lab/README.es.md)

## Proyecto original

Se conservaron el [carrito HTML](shopping-cart.html), la [hoja de estilos](style.css) y las imágenes originales. El nuevo frontend en `aws-lab/frontend/` usa los mismos tres productos y sus imágenes. El laboratorio simula un carrito sin pagos ni pedidos reales.
