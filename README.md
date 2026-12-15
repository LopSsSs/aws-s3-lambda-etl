<p align="center"><img src="docs/img/banner.svg" alt="AWS — S3 + Lambda + CloudWatch" width="100%"></p>

<p align="center"><img alt="AWS" src="https://img.shields.io/badge/AWS-S3%20%2B%20Lambda-ff9900?logo=amazonaws&logoColor=white?style=flat-square"> <img alt="Python" src="https://img.shields.io/badge/Python-3.12-3776ab?logo=python&logoColor=white?style=flat-square"> <img alt="SAM" src="https://img.shields.io/badge/SAM-infraestructura-232f3e?style=flat-square"> <img alt="Tests" src="https://img.shields.io/badge/tests-3%2F3-2ea44f?style=flat-square"></p>

# Demo AWS — S3 + Lambda + CloudWatch

Mini-proyecto para demostrar, con código real, el flujo AWS más pedido en
ofertas junior de automatización/datos: un fichero llega a S3, una Lambda
lo procesa y el resultado queda en S3 con logs en CloudWatch.

## Arquitectura

```
CSV -> s3://<bucket>/input/ -> (evento S3) -> Lambda Python
     -> limpia filas sucias, agrega totales por categoria
     -> s3://<bucket>/output/<nombre>.json
     -> logs JSON estructurados en CloudWatch Logs
```

- `app/lambda_handler.py`: handler + lógica pura testeable sin AWS.
- `template.yaml`: infraestructura como código con AWS SAM (bucket,
  Lambda, permisos IAM mínimos de lectura/escritura sobre ese bucket y
  trigger S3 solo para `input/*.csv`).
- `tests/`: tests con un S3 falso, sin cuenta de AWS.
- `data/sales.csv`: datos de ejemplo con filas sucias a propósito.

## Ejecutar en local (sin AWS)

```bash
python3 -m unittest discover tests   # 3 tests
python3 app/local_run.py             # simula el procesamiento
```

## Desplegar en AWS (cuenta propia)

Requisitos: cuenta de AWS, AWS CLI y SAM CLI configurados con un usuario
con permisos. Nunca compartas claves de acceso con nadie.

```bash
sam build
sam deploy --guided   # region eu-west-1 o eu-south-2, stack demo-aws
aws s3 cp data/sales.csv s3://<bucket>/input/sales.csv
aws s3 cp s3://<bucket>/output/sales.json -
sam logs --stack-name demo-aws --tail   # logs en CloudWatch
```

Coste: con este volumen entra en la capa gratuita de Lambda y S3 cuesta
céntimos; aun así, pon una alerta de facturación y borra al terminar:

```bash
aws s3 rm s3://<bucket> --recursive
sam delete --stack-name demo-aws
```

## Decisiones

- Lógica pura separada de boto3: se testea sin AWS y el handler solo
  orquesta S3.
- Logs JSON estructurados: en CloudWatch se filtran por `event`,
  `rows_discarded`, etc.
- Permisos IAM mínimos: la Lambda solo lee/escribe en su bucket.
- Trigger limitado a `input/*.csv`: el JSON de salida no redispara la
  función (sin bucles).

## Qué decir en entrevista

«Monté un flujo S3 → Lambda → S3 con SAM: al subir un CSV, la Lambda lo
limpia, agrega totales y escribe un JSON, con logs estructurados en
CloudWatch y tests sin AWS usando un cliente S3 falso. Lo siguiente sería
añadir una cola SQS para reintentos y alarmas de CloudWatch.»
