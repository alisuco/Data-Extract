import re
import spacy
from datetime import datetime


def extract_nlp_data(textract_data):
    """
    Extrai apenas data, número e série da NF usando busca simples e spaCy.
    
    :param textract_data: dados extraídos do Textract
    :return: dicionário com data_emissao, numero_nota_fiscal, serie_nota_fiscal
    """
    try:
        result = {}
        
        # Palavras-chave para busca contextual
        data_keywords = ["data", "emissão", "emissao"]
        numero_keywords = ["número", "numero", "nf", "nota", "fiscal"]
        serie_keywords = ["série", "serie", "ser"]
        
        # Busca nos dados do Textract
        for key, value in textract_data.items():
            key_lower = key.lower()
            
            # Busca data de emissão
            data_encontrada = any(palavra in key_lower for palavra in data_keywords)
            if data_encontrada and "data_emissao" not in result:
                date_pattern = r"\b(\d{1,2})[\/\-\.](\d{1,2})[\/\-\.](\d{4})\b"
                date_match = re.search(date_pattern, value)
                if date_match:
                    day, month, year = date_match.groups()
                    try:
                        datetime(int(year), int(month), int(day))
                        result["data_emissao"] = (
                            f"{day.zfill(2)}/{month.zfill(2)}/{year}"
                        )
                    except ValueError:
                        continue
            
            # Busca número da NF
            numero_encontrado = any(palavra in key_lower for palavra in numero_keywords)
            if numero_encontrado and "numero_nota_fiscal" not in result:
                # Busca números de 6+ dígitos, evitando CPF/CNPJ
                numbers = re.findall(r"\b(\d{6,9})\b", value)
                for num in numbers:
                    # Evita números em formato de CPF/CNPJ
                    pattern = rf"[\d\.]*{re.escape(num)}[\d\.\-]*"
                    if not re.search(pattern, value):
                        result["numero_nota_fiscal"] = num
                        break
                    elif "." not in value and "-" not in value:
                        # Se não tem pontos/traços, é número da NF
                        result["numero_nota_fiscal"] = num
                        break
            
            # Busca série
            serie_encontrada = any(palavra in key_lower for palavra in serie_keywords)
            if serie_encontrada and "serie_nota_fiscal" not in result:
                serie_match = re.search(r"\b(\d{1,3})\b", value)
                if serie_match:
                    result["serie_nota_fiscal"] = serie_match.group(1).zfill(3)

        # Se não encontrou data por contexto, usa spaCy para identificar datas
        if "data_emissao" not in result:
            try:
                nlp = spacy.load("pt_core_news_sm")
                all_text = " ".join([f"{k} {v}" for k, v in textract_data.items()])
                doc = nlp(all_text)
                
                for ent in doc.ents:
                    if ent.label_ == "DATE":
                        date_pattern = r"\b(\d{1,2})[\/\-\.](\d{1,2})[\/\-\.](\d{4})\b"
                        date_match = re.search(date_pattern, ent.text)
                        if date_match:
                            day, month, year = date_match.groups()
                            try:
                                datetime(int(year), int(month), int(day))
                                result["data_emissao"] = (
                                    f"{day.zfill(2)}/{month.zfill(2)}/{year}"
                                )
                                break
                            except ValueError:
                                continue
            except Exception:
                # Se spaCy falhar, continua sem a data
                pass

        # Se ainda não encontrou data, usa regex geral como último recurso
        if "data_emissao" not in result:
            all_text = " ".join([f"{k} {v}" for k, v in textract_data.items()])
            date_pattern = r"\b(\d{1,2})[\/\-\.](\d{1,2})[\/\-\.](\d{4})\b"
            date_matches = re.findall(date_pattern, all_text)
            for day, month, year in date_matches:
                try:
                    datetime(int(year), int(month), int(day))
                    result["data_emissao"] = f"{day.zfill(2)}/{month.zfill(2)}/{year}"
                    break
                except ValueError:
                    continue
        
        return result
        
    except Exception as e:
        return {"error": f"Erro no processamento NLP: {str(e)}"}
