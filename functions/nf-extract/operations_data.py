import boto3

def send_textract(file_content):
    """
    Executa o Textract analyze_document em um arquivo e retorna pares chave-valor detectados.

    :param file_content: conteúdo do arquivo recebido na rota
    :return: dicionário com os dados extraídos (chave-valor)
    """
    textract = boto3.client("textract")

    # Executa o Textract
    response = textract.analyze_document(
        Document={"Bytes": file_content}, FeatureTypes=["FORMS", "TABLES"]
    )

    # Mapas de blocos
    key_map = {}
    value_map = {}
    block_map = {}

    for block in response["Blocks"]:
        block_id = block["Id"]
        block_map[block_id] = block

        if block["BlockType"] == "KEY_VALUE_SET":
            if "KEY" in block.get("EntityTypes", []):
                key_map[block_id] = block
            else:
                value_map[block_id] = block

    # Função para extrair o texto de um bloco
    def get_text(block):
        text = ""
        if "Relationships" in block:
            for rel in block["Relationships"]:
                if rel["Type"] == "CHILD":
                    for child_id in rel["Ids"]:
                        word = block_map[child_id]
                        if word["BlockType"] == "WORD":
                            text += word["Text"] + " "
                        elif word["BlockType"] == "SELECTION_ELEMENT":
                            if word["SelectionStatus"] == "SELECTED":
                                text += "☑ "
        return text.strip()

    # Função para buscar valor correspondente à chave
    def find_value_for_key(key_block):
        if "Relationships" in key_block:
            for rel in key_block["Relationships"]:
                if rel["Type"] == "VALUE":
                    for value_id in rel["Ids"]:
                        value_block = value_map.get(value_id)
                        return get_text(value_block)
        return ""

    # Extração final
    dados_extraidos = {}
    for key_id, key_block in key_map.items():
        key_text = get_text(key_block)
        value_text = find_value_for_key(key_block)

        if key_text and value_text:
            dados_extraidos[key_text] = value_text

    return dados_extraidos


def upload_s3(bucket, directory, filename, file_content):
    """
    Faz o upload de um objeto para um bucket S3 da AWS.

    :param bucket: Nome do bucket S3 de destino.
    :param directory: Diretório (prefixo) dentro do bucket onde o arquivo será salvo.
    :param filename: Nome do arquivo (chave) a ser salvo.
    :param file_content: Conteúdo do arquivo a ser enviado.
    """
    s3 = boto3.client("s3")
    s3.put_object(Bucket=bucket, Key=f"{directory}/{filename}", Body=file_content)
