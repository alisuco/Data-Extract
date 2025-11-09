# Usa a imagem base oficial do AWS Lambda para o Python 3.12
FROM public.ecr.aws/lambda/python:3.12

# Instala as ferramentas de linha de comando necessárias
RUN dnf install -y findutils binutils

# Define um diretório de trabalho dentro do container
WORKDIR /var/task

# Copia apenas o arquivo de requisitos para aproveitar o cache do Docker
COPY requirements.txt .

# Cria o diretório de destino, seguindo a estrutura que o Lambda espera
RUN mkdir -p /asset/python/lib/python3.12/site-packages

# Instala as dependências diretamente no diretório de destino
RUN pip install --no-cache-dir -r requirements.txt -t /asset/python/lib/python3.12/site-packages

# ----- ETAPA DE OTIMIZAÇÃO -----
RUN set -e && \
    LIB_DIR="/asset/python" && \
    echo "Tamanho original:" && \
    du -sh $LIB_DIR && \
    \
    # Otimizações gerais e seguras
    find $LIB_DIR -type d -name "__pycache__" -exec rm -r {} + && \
    find $LIB_DIR -type d -name "tests" -exec rm -r {} + && \
    find $LIB_DIR -type d -name "test" -exec rm -r {} + && \
    \
    \
    # Strip: remove símbolos de depuração de arquivos binários (.so)
    find $LIB_DIR -name "*.so" -not -path "*/*aws_lambda_powertools*/*" -exec strip {} \; && \
    \
    echo "Tamanho final otimizado:" && \
    du -sh $LIB_DIR

# O comando padrão não é importante
CMD ["/bin/bash"]
