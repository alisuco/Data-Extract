#!/bin/bash

# Para o script se qualquer comando falhar
set -e

# --- Configuração ---
IMAGE_NAME="layer-libs-builder"
ZIP_FILE_NAME="layer-libs.zip"
PYTHON_DIR="python"

# --- Início do Script ---
echo "Limpando arquivos de builds anteriores..."
rm -f "${ZIP_FILE_NAME}"
rm -rf "${PYTHON_DIR}"

echo "Passo 1: Construindo a imagem Docker '${IMAGE_NAME}'..."
docker build -t "${IMAGE_NAME}" .

echo "Passo 2: Criando um contêiner temporário para extrair os arquivos do layer..."
CONTAINER_ID=$(docker create ${IMAGE_NAME})

echo "Passo 3: Copiando o diretório '${PYTHON_DIR}' otimizado do contêiner..."
docker cp "${CONTAINER_ID}:/asset/${PYTHON_DIR}" .

echo "Passo 4: Limpando o contêiner temporário..."
docker rm -v "${CONTAINER_ID}"

echo "Passo 5: Compactando o diretório '${PYTHON_DIR}' para '${ZIP_FILE_NAME}'..."
zip -r9 "${ZIP_FILE_NAME}" "${PYTHON_DIR}"

echo "Passo 6: Limpando o diretório '${PYTHON_DIR}' local..."
rm -rf "${PYTHON_DIR}"

echo "Passo 7: Excluindo a imagem Docker '${IMAGE_NAME}'..."
docker rmi "${IMAGE_NAME}"

echo "---"
echo "✅ Concluído!"
echo "O arquivo de bibliotecas para layer está pronto em: ${ZIP_FILE_NAME}"
echo "Verificando a estrutura do novo zip (deve começar com 'python/'):"
unzip -l "${ZIP_FILE_NAME}" | head -n 5
