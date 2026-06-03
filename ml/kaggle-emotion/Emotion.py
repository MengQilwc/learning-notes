# 一行代码实现情感分析
from transformers import pipeline
classifier = pipeline("sentiment-analysis")
classifier("I love learning AI!")