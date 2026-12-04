import os
import time
import logging
import unicodedata

import joblib
import nltk
import numpy as np
from flask import Flask, request, jsonify
from PIL import Image

from nltk.corpus import stopwords
from nltk.stem import SnowballStemmer
from nltk.tokenize import word_tokenize

from tensorflow import keras


# =========================================================
# CONFIGURACION
# =========================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

IMG_SIZE = (224, 224)

class_names = [
    "Alcancia",
    "Banco",
    "Billete",
    "Cartera",
    "Moneda",
    "Reportes Financieros",
    "Tarjeta",
]

MAPA_CLASES = {
    "Alcancia": "alcancia",
    "Banco": "banco",
    "Billete": "billete",
    "Cartera": "cartera",
    "Moneda": "moneda",
    "Reportes Financieros": "reportes_financieros",
    "Tarjeta": "tarjeta_credito",
}


# =========================================================
# CARGAR RECURSOS NLTK
# =========================================================

for recurso in ["punkt", "punkt_tab", "stopwords"]:
    nltk.download(recurso, quiet=True)

stemmer = SnowballStemmer("spanish")
STOP = set(stopwords.words("spanish"))


# =========================================================
# CARGAR MODELOS ENTRENADOS
# =========================================================

modelo_svm = joblib.load(os.path.join(BASE_DIR, "modelo_svm.pkl"))
tfidf = joblib.load(os.path.join(BASE_DIR, "tfidf.pkl"))

model = keras.models.load_model(
    os.path.join(BASE_DIR, "modelo_imagen.keras")
)


# =========================================================
# PREPROCESAMIENTO DE TEXTO
# =========================================================

def quitar_acentos(texto):
    nfd = unicodedata.normalize("NFD", texto)

    texto_sin_acentos = "".join(
        caracter
        for caracter in nfd
        if unicodedata.category(caracter) != "Mn"
    )

    return texto_sin_acentos


def preprocesar_texto(texto):
    texto = texto.lower()

    texto = quitar_acentos(texto)

    tokens = word_tokenize(texto, language="spanish")

    tokens = [
        palabra
        for palabra in tokens
        if palabra.isalpha()
    ]

    tokens = [
        palabra
        for palabra in tokens
        if palabra not in STOP
    ]

    tokens = [
        stemmer.stem(palabra)
        for palabra in tokens
    ]

    return " ".join(tokens)


def predecir_intencion(texto):
    texto_proc = preprocesar_texto(texto)
    vector = tfidf.transform([texto_proc])

    return modelo_svm.predict(vector)[0]


# =========================================================
# CLASIFICADOR DE IMAGEN
# =========================================================

def clasificar_imagen_pil(img):
    img = img.convert("RGB").resize(IMG_SIZE)

    arr = np.expand_dims(
        np.array(img, dtype="float32"),
        axis=0
 
