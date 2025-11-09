import base64
import json
import time
from datetime import datetime
from requests_toolbelt.multipart import decoder
from model_llm import json_formated_for_LLM
from operations_data import upload_s3, send_textract
import boto3

# Configurações
bucket = "bucket-projeto-3"
directory_money = "dinheiro"
directory_others = "outros"

# Cliente CloudWatch
cloudwatch = boto3.client('cloudwatch')
logs = boto3.client('logs')

def lambda_handler(event, context):
    # Início do processamento
    start_time = time.time()
    execution_id = context.aws_request_id
    log_data = {
        'execution_id': execution_id,
        'event': 'LambdaStarted',
        'timestamp': datetime.now().isoformat()
    }
    log_to_cloudwatch('Execution', json.dumps(log_data))
    
    try:
        content_type = event["headers"].get("content-type") or event["headers"].get(
            "Content-Type"
        )

        if not content_type:
            error_msg = "Content-Type inválido ou ausente"
            log_error(execution_id, 'ValidationError', error_msg)
            put_metric('ValidationErrors', 1)
            return error_response(400, "Bad Request", error_msg)

        body = base64.b64decode(event["body"])
        multipart_data = decoder.MultipartDecoder(body, content_type)

        for part in multipart_data.parts:
            header = part.headers.get(b"Content-Disposition", b"").decode()
            if "filename=" in header:
                filename = header.split("filename=")[1].strip('"')
                extension = filename.split(".")[-1].lower()
                file_content = part.content

                # Log de arquivo recebido
                log_data = {
                    'execution_id': execution_id,
                    'event': 'FileReceived',
                    'filename': filename,
                    'file_size': len(file_content),
                    'extension': extension,
                    'timestamp': datetime.now().isoformat()
                }
                log_to_cloudwatch('Processing', json.dumps(log_data))

                if extension not in ["png", "jpg", "pdf"]:
                    error_msg = f"Extensão não suportada: {extension}"
                    log_error(execution_id, 'UnsupportedType', error_msg)
                    put_metric('UnsupportedTypes', 1)
                    return error_response(415, "Unsupported Media Type", error_msg)

                # Processamento com Textract
                textract_start = time.time()
                textract_data = send_textract(file_content)
                textract_time = time.time() - textract_start
                
                log_data = {
                    'execution_id': execution_id,
                    'event': 'TextractCompleted',
                    'processing_time': textract_time,
                    'fields_extracted': len(textract_data),
                    'timestamp': datetime.now().isoformat()
                }
                log_to_cloudwatch('Processing', json.dumps(log_data))
                put_metric('TextractProcessingTime', textract_time)

                # Processamento com LLM
                llm_start = time.time()
                json_final = json_formated_for_LLM(textract_data)
                llm_time = time.time() - llm_start
                
                log_data = {
                    'execution_id': execution_id,
                    'event': 'LLMProcessingCompleted',
                    'processing_time': llm_time,
                    'timestamp': datetime.now().isoformat()
                }
                log_to_cloudwatch('Processing', json.dumps(log_data))
                put_metric('LLMProcessingTime', llm_time)

                # Upload para S3
                upload_start = time.time()
                if json_final["forma_pgto"] in ["DINHEIRO", "PIX"]:
                    upload_s3(bucket, directory_money, filename, file_content)
                    payment_type = 'money'
                else:
                    upload_s3(bucket, directory_others, filename, file_content)
                    payment_type = 'others'
                upload_time = time.time() - upload_start
                
                # Métricas de sucesso
                total_time = time.time() - start_time
                put_metric('SuccessProcess', 1)
                put_metric('TotalProcessingTime', total_time)
                put_metric('PaymentType', 1, [{'Name': 'Type', 'Value': payment_type}])

                log_data = {
                    'execution_id': execution_id,
                    'event': 'ProcessCompleted',
                    'status': 'success',
                    'total_time': total_time,
                    'filename': filename,
                    'payment_type': payment_type,
                    'invoice_data': json_final,
                    'timestamp': datetime.now().isoformat()
                }
                log_to_cloudwatch('Execution', json.dumps(log_data))

                return {
                    "statusCode": 201,
                    "body": json.dumps(json_final, ensure_ascii=False),
                }

    except Exception as e:
        error_time = time.time() - start_time
        log_error(execution_id, 'ProcessError', str(e), error_time)
        put_metric('ProcessErrors', 1)
        return error_response(500, "Internal Server Error", str(e))

def log_to_cloudwatch(log_stream, message):
    try:
        logs.put_log_events(
            logGroupName='/aws/lambda/NFEProcessor',
            logStreamName=log_stream,
            logEvents=[{
                'timestamp': int(round(time.time() * 1000)),
                'message': message
            }]
        )
    except Exception as e:
        print(f"Erro ao enviar log: {str(e)}")

def log_error(execution_id, error_type, error_msg, processing_time=None):
    error_data = {
        'execution_id': execution_id,
        'event': 'Error',
        'error_type': error_type,
        'error_message': error_msg,
        'timestamp': datetime.now().isoformat()
    }
    if processing_time:
        error_data['processing_time'] = processing_time
    
    log_to_cloudwatch('Errors', json.dumps(error_data))

def put_metric(metric_name, value, dimensions=None):
    metric_data = {
        'MetricName': metric_name,
        'Value': value,
        'Unit': 'Count' if isinstance(value, int) else 'Seconds',
        'Timestamp': datetime.now(),
        'Namespace': 'NFEProcessor'
    }
    
    if dimensions:
        metric_data['Dimensions'] = dimensions
    
    try:
        cloudwatch.put_metric_data(
            Namespace='NFEProcessor',
            MetricData=[metric_data]
        )
    except Exception as e:
        print(f"Erro ao enviar métrica: {str(e)}")

def error_response(status_code, error, message):
    return {
        "statusCode": status_code,
        "body": json.dumps({"error": error, "message": message})
    }