import requests
import re
import json


def load_context(extracted_data):
    """
    Processa os dados extraídos para buscar informações
    adicionais sobre a empresa emissora na internet.

    Estratégia simplificada:
    1. Busca CNPJ nos dados do Textract
    2. Se encontrar, consulta API oficial da Receita Federal
    3. Se não encontrar, retorna mensagem de aviso

    :param extracted_data: Dicionário com dados extraídos
    :return: Dicionário com informações adicionais da empresa ou None
    """
    if not extracted_data:
        return None

    # Busca CNPJ nos dados do Textract
    cnpj = extract_cnpj_from_data(extracted_data)
    if cnpj:
        context = search_data_cnpj(cnpj)
        if context:
            return context

    else:
        return {
            "mensagem": "CNPJ não encontrado para busca adicional na internet.",
            "observacao": (
                "Foco deve ser mantido somente nos dados extraídos pelo OCR"
            ),
        }

    return None


def extract_cnpj_from_data(extracted_data):
    """
    Extrai CNPJ dos dados extraídos usando regex robusto.

    :param extracted_data: Dicionário com dados extraídos
    :return: CNPJ formatado ou None se não encontrar
    """
    if not extracted_data:
        return None

    # Padrão regex para CNPJ (com ou sem formatação)
    cnpj_pattern = r"(\d{2}\.?\d{3}\.?\d{3}\/?\d{4}-?\d{2})"

    # Primeiro: busca com indicadores contextuais
    for key, value in extracted_data.items():
        text = f"{key} {value}".lower()

        # Procura por indicadores de CNPJ
        indicators = ["cnpj", "empresa", "emissor", "razão social", "doc"]
        if any(indicator in text for indicator in indicators) or "cnpj" in key.lower():
            match = re.search(cnpj_pattern, str(value))
            if match:
                cnpj = match.group(1)
                cnpj_clean = re.sub(r"[^\d]", "", cnpj)
                return format_cnpj(cnpj_clean)

    # Segundo: busca qualquer padrão CNPJ nos valores
    for key, value in extracted_data.items():
        match = re.search(cnpj_pattern, str(value))
        if match:
            cnpj = match.group(1)
            cnpj_clean = re.sub(r"[^\d]", "", cnpj)
            return format_cnpj(cnpj_clean)

    return None


def search_data_cnpj(cnpj):
    """
    Busca informações da empresa por CNPJ usando API oficial da ReceitaWS.

    :param cnpj: CNPJ da empresa (formatado ou não)
    :return: Dicionário com dados da empresa ou None se não encontrar
    """
    if not cnpj:
        return None

    # Remove formatação do CNPJ
    cnpj_clean = re.sub(r"[^\d]", "", str(cnpj))

    if len(cnpj_clean) != 14:
        return None

    try:
        # API pública para consulta de CNPJ
        url = f"https://www.receitaws.com.br/v1/cnpj/{cnpj_clean}"

        headers = {
            "User-Agent": (
                "Mozilla/5.0 (X11; Linux x86_64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/91.0.4472.124 Safari/537.36"
            )
        }

        response = requests.get(url, headers=headers, timeout=10)

        if response.status_code == 200:
            data = response.json()

            if data.get("status") == "OK":
                return {
                    "fonte": "cnpj_api",
                    "cnpj": data.get("cnpj", ""),
                    "nome": data.get("nome", ""),
                    "fantasia": data.get("fantasia", ""),
                    "endereco": {
                        "logradouro": data.get("logradouro", ""),
                        "numero": data.get("numero", ""),
                        "complemento": data.get("complemento", ""),
                        "bairro": data.get("bairro", ""),
                        "municipio": data.get("municipio", ""),
                        "uf": data.get("uf", ""),
                    },
                    "situacao": data.get("situacao", ""),
                    "atividade_principal": data.get("atividade_principal", []),
                }

        # Se status != 200, retorna None
        return None

    except requests.RequestException as e:
        print(f"Erro ao consultar CNPJ: {e}")
        return None
    except json.JSONDecodeError as e:
        print(f"Erro ao decodificar resposta da API: {e}")
        return None
    except Exception as e:
        print(f"Erro inesperado na consulta CNPJ: {e}")
        return None


# Funções auxiliares

def format_cnpj(cnpj_clean):
    """
    Formata CNPJ limpo no padrão XX.XXX.XXX/XXXX-XX

    :param cnpj_clean: CNPJ apenas com números
    :return: CNPJ formatado
    """
    if len(cnpj_clean) != 14:
        return cnpj_clean

    return (
        f"{cnpj_clean[:2]}.{cnpj_clean[2:5]}."
        f"{cnpj_clean[5:8]}/{cnpj_clean[8:12]}-"
        f"{cnpj_clean[12:14]}"
    )
