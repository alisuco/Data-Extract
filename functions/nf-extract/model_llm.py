import json
import boto3
from context_data import load_context
from process_data import extract_nlp_data


def json_formated_for_LLM(extracted_data):
    """
    Processa dados extraídos da NF usando LLM para estruturação em JSON.

    Esta função envia os dados brutos extraídos da nota fiscal para o
    modelo DeepSeek R1 via AWS Bedrock, que analisa e estrutura as informações
    em um formato JSON padronizado com campos específicos de notas fiscais.

    :param extracted_data: Dicionário com dados extraídos
                         (pares chave-valor detectados no documento)
    :return: Dicionário JSON estruturado com campos padronizados da nota fiscal
             ou dicionário de erro em caso de falha no processamento
    """
    # Prompt otimizado para extração estruturada de dados fiscais

    context = load_context(extracted_data)
    nlp_data = extract_nlp_data(extracted_data)

    prompt = f"""Extraia dados de nota fiscal e retorne APENAS JSON válido.

    DADOS OCR: {json.dumps(extracted_data, ensure_ascii=False)}
    DADOS EMPRESA: {json.dumps(context, ensure_ascii=False)}
    DADOS NLP: {json.dumps(nlp_data, ensure_ascii=False)}

    MAPEAMENTO:
    - nome_emissor: Razão social (MAIÚSCULA) com LTDA/SA/ME/EPP
    - CNPJ_emissor: XX.XXX.XXX/XXXX-XX
    - endereco_emissor: Endereço completo (MAIÚSCULO, expanda R→RUA, AV→AVENIDA)
    - CNPJ_CPF_consumidor: CPF XXX.XXX.XXX-XX ou CNPJ XX.XXX.XXX/XXXX-XX
    - data_emissao: DD/MM/AAAA
    - numero_nota_fiscal: 6 a 9 dígitos
    - serie_nota_fiscal: 3 dígitos
    - valor_total: Formato original
    - forma_pgto: DINHEIRO|PIX|CREDITO|DEBITO|TRANSFERENCIA

    RESPOSTA (apenas JSON):###"""

    bedrock = boto3.client("bedrock-runtime", region_name="us-east-1")

    try:
        response = bedrock.invoke_model(
            modelId="us.deepseek.r1-v1:0",
            contentType="application/json",
            accept="application/json",
            body=json.dumps(
                {
                    "prompt": prompt,
                    "max_tokens": 2000,
                    "temperature": 0.1,
                    "stop": ["###"],
                }
            ),
        )

        response_raw = response["body"].read().decode("utf-8")
        print("Resposta bruta do modelo LLM:", response_raw)

        start_idx = response_raw.find("{")
        end_idx = response_raw.rfind("}") + 1

        if start_idx == -1 or end_idx == -1:
            raise ValueError("JSON não encontrado na resposta")

        response_body = json.loads(response_raw)
        output_text = response_body.get("choices")[0].get("text")

        # Limpa a resposta e extrai JSON
        cleaned_text = output_text.strip()

        # Remove possíveis prefixos de markdown
        if "```json" in cleaned_text:
            cleaned_text = cleaned_text.split("```json")[1].split("```")[0].strip()

        # Encontra o JSON na resposta
        json_start = cleaned_text.find("{")
        json_end = cleaned_text.rfind("}") + 1

        if json_start != -1 and json_end > json_start:
            json_str = cleaned_text[json_start:json_end]
            return json.loads(json_str)

        # Se não encontrou JSON válido, tenta parsear a resposta inteira
        return json.loads(cleaned_text)

    except Exception as e:
        return {
            "statusCode": 415,
            "error": "Não foi possível decodificar a resposta do modelo",
            "raw_output": (
                response_raw
                if "response_raw" in locals()
                else "Resposta não disponível"
            ),
            "exception": str(e),
        }
