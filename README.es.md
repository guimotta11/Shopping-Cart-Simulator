[English](README.md) · [Português](README.pt-BR.md) · **Español**

# Carrito de compras serverless en AWS

[![Validación del laboratorio de AWS](https://github.com/guimotta11/Shopping-Cart-Simulator/actions/workflows/aws-lab.yml/badge.svg?event=pull_request)](https://github.com/guimotta11/Shopping-Cart-Simulator/actions/workflows/aws-lab.yml)

Este laboratorio amplía el carrito original en HTML y CSS con un carrito personal almacenado en Amazon DynamoDB y una API autenticada. La plantilla AWS SAM define un origen privado en Amazon S3, Amazon CloudFront, Amazon Cognito, API Gateway, AWS Lambda, DynamoDB y Amazon CloudWatch.

- Inicia sesión con Cognito y modifica las cantidades o elimina productos en una interfaz adaptable.
- Guarda el carrito de cada usuario en DynamoDB. Lambda calcula los precios y totales en el servidor en unidades enteras de centavos.
- Consulta los registros de la API y Lambda y ejecuta pruebas de integración reproducibles con dos usuarios aislados.

[Guía de arquitectura, implementación, pruebas y eliminación](aws-lab/README.es.md)

## Resultados de las pruebas en AWS

El 29/12/2026 (UTC), el despliegue completo en `us-east-2` superó las **24 comprobaciones automatizadas de integración** con `FrontendMode=cloudfront`. Una prueba adicional en el navegador confirmó el inicio de sesión y la persistencia del carrito entre sesiones.

| Servicio | Resultado observado |
|---|---|
| CloudFront y S3 privado | CloudFront sirvió el sitio y el archivo `config.json` por HTTPS (HTTP 200). El bucket de S3 almacenó siete archivos y denegó el acceso anónimo (HTTP 403). |
| Cognito y API Gateway | Dos usuarios de prueba iniciaron sesión y mantuvieron carritos independientes. La API devolvió HTTP 401 para solicitudes sin token o con un token inválido. Lambda rechazó un token de identidad con HTTP 403. |
| DynamoDB | Una lectura con consistencia fuerte confirmó dos teclados en el carrito del usuario autenticado. Tras eliminar los artículos, el carrito quedó vacío. |
| CloudWatch | En ambas pruebas, API Gateway registró 25 solicitudes, incluidas tres solicitudes preliminares de CORS, cinco respuestas 4xx esperadas y ninguna respuesta 5xx. Las 20 invocaciones de Lambda coincidieron con los identificadores de las solicitudes de la API, sin errores ni limitaciones de tasa. |

En el navegador, inicié sesión con Cognito mediante el flujo de código de autorización de OAuth 2.0 con PKCE (S256) y cambié la contraseña temporal. Añadí dos teclados mecánicos por un total de **R$ 1.300,00**. La cantidad y el total se mantuvieron al recargar la página y al cerrar la sesión y volver a iniciarla. Eliminé los teclados y recargué la página. El carrito seguía vacío y el total era de R$ 0,00.

[PR #1](https://github.com/guimotta11/Shopping-Cart-Simulator/pull/1) · [Comprobaciones automatizadas](aws-lab/evidence/shopping-cart-cloudfront-evidence.json) · [Resultados del navegador y de CloudWatch](aws-lab/evidence/shopping-cart-pr1-validation.json) · [Guía del laboratorio](aws-lab/README.es.md)

El 22/12, las 22 comprobaciones se completaron correctamente con el frontend local mientras la cuenta esperaba la verificación de AWS. [Evidencias del modo local](aws-lab/evidence/2026-12-22.json)

## Proyecto original

Se conservaron el [carrito HTML](shopping-cart.html), la [hoja de estilos](style.css) y las imágenes originales. El nuevo frontend en `aws-lab/frontend/` usa los mismos tres productos y sus imágenes. El laboratorio simula un carrito sin pagos ni pedidos reales.
