# Retail Lakehouse

This project implements a medallion architecture for a retail business model, initially the datasets were downloaded from "Brazilian E-Commerce Public Dataset" which source comes from Kaggle.

## Project structure

```

retail-lakehouse/
├── docker-compose.yml
├── data/raw/          # CSVs de Olist
├── pipelines/
│   |── ingestion/
|   └── transformation/
├── sql/
│   ├── bronze/
│   ├── silver/
│   └── gold/
├── notebooks/
|── docs/
|── tests/
|── .gitignore
└── .env.example
```