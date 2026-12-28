"""Connaissances du domaine : Sujet 5, données synthétiques et data augmentation.

Les thèmes reprennent les quatre fonctionnalités attendues dans l'énoncé. Ils servent
à initialiser la base ; le spécialiste modifie ensuite les mots-clés depuis l'interface.
"""

THEMES = {
    "Génération à grande échelle": {
        "description": "Algorithmes et plateformes pour créer rapidement de grands volumes "
                       "de lignes synthétiques (tests de charge, entraînement).",
        "keywords": {
            "synthetic data generation": 3, "tabular data generation": 3,
            "synthetic tabular data": 3, "tabular diffusion": 3, "tabular gan": 3,
            "ctgan": 3, "tvae": 3, "tabddpm": 3, "synthetic data generator": 3,
            "synthetic data platform": 3, "generate synthetic data": 3,
            "synthetic data": 1, "synthetic dataset": 1, "synthetic records": 2,
            "synthetic time series": 2, "relational synthetic data": 3,
            "test data": 1, "scalable": 1, "large-scale": 1, "generative model": 1,
            "diffusion model": 1, "copula": 1, "sdk": 1, "nouvelle version": 3,
        },
    },
    "Fidélité et vie privée": {
        "description": "Métriques de validation : similitude statistique, score d'anonymat, "
                       "risque de réidentification.",
        "keywords": {
            "privacy-preserving synthetic data": 3, "private synthetic data": 3,
            "synthetic data quality": 3, "synthetic data evaluation": 3,
            "re-identification": 3, "reidentification": 3, "membership inference": 3,
            "differential privacy": 3, "differentially private": 3,
            "distance to closest record": 3, "train on synthetic": 3, "disclosure risk": 3,
            "privacy": 2, "fidelity": 2, "anonymization": 2, "anonymisation": 2,
            "anonymized": 2, "k-anonymity": 2, "statistical similarity": 2,
            "gdpr": 2, "personal data": 2, "memorization": 1, "utility": 1, "leakage": 1,
        },
    },
    "Cas d'usage sectoriels": {
        "description": "Retours d'expérience dans les secteurs régulés : banque, santé, "
                       "assurance, télécoms.",
        "keywords": {
            "synthetic patient": 3, "synthetic health data": 3, "synthetic medical": 3,
            "synthetic financial": 3, "synthetic transactions": 3, "synthetic ehr": 3,
            "electronic health records": 2, "clinical trial": 2, "clinical": 2,
            "healthcare": 2, "patient": 2, "hospital": 2, "medical": 2, "bank": 2,
            "banking": 2, "financial services": 2, "fraud detection": 2, "fraud": 2,
            "insurance": 2, "insurer": 2, "telecom": 2, "case study": 1, "regulated": 1,
            "finance": 2, "health": 2, "telco": 2, "5g": 2,
        },
    },
    "Data Augmentation": {
        "description": "Nouveaux générateurs de données d'entraînement pour les pipelines "
                       "Big Data et le machine learning.",
        "keywords": {
            "data augmentation": 3, "augmentation method": 3, "image augmentation": 3,
            "text augmentation": 3, "augmented data": 2, "synthetic training data": 3,
            "augmentation": 2, "oversampling": 2, "smote": 3, "mixup": 3, "cutmix": 3,
            "class imbalance": 2, "imbalanced data": 2, "minority class": 2,
            "low-resource": 1, "few-shot": 1, "training data": 1, "training set": 1,
        },
    },
}

# Au moins un de ces termes (ou une technologie surveillée) doit apparaître pour qu'un
# article soit dans le sujet. "\w*" couvre pluriels et variantes.
CORE_PATTERNS = [
    r"synthetic (?:\w+[ -]){0,3}?(?:data|datasets?|records?|patients?|tables?|tabular|"
    r"populations?|samples?|cohorts?|transactions?|images?|ehrs?|time series)",
    r"synthetically generated", r"artificial(?:ly generated)? data",
    r"data augmentation\w*", r"augmented (?:data|datasets?|samples?)",
    r"(?:image|text|tabular|audio|time series|dataset) augmentation",
    r"tabular (?:data )?(?:generation|synthesis|diffusion|gans?|generative)",
    r"(?:generation|synthesis|generating|synthesi[sz]ing) (?:of )?tabular",
    r"donn[ée]es synth[ée]tiques", r"augmentation de donn[ée]es",
]

# Technologies citées dans l'énoncé, puis écosystème proche. "strong" : le nom suffit
# à lui seul pour rattacher l'article au sujet.
TECHNOLOGIES = {
    "Gretel": {"pattern": r"gretel(?:\.ai|[ -]ai|[ -]synthetics)?", "type": "Plateforme", "strong": True},
    "MOSTLY AI": {"pattern": r"mostly[ -]?ai|mostlyai", "type": "Plateforme", "strong": True},
    "YData": {"pattern": r"ydata(?:[ -]\w+)?", "type": "Plateforme", "strong": True},
    "SDV": {"pattern": r"sdv|synthetic data vault|datacebo", "type": "Bibliothèque", "strong": True},
    "Tonic.ai": {"pattern": r"tonic(?:\.ai|[ -]ai)", "type": "Plateforme", "strong": True},
    "Synthcity": {"pattern": r"synthcity", "type": "Bibliothèque", "strong": True},
    "NVIDIA NeMo / Nemotron": {"pattern": r"nemotron|nemo (?:data designer|curator|safe synthesizer)", "type": "Plateforme", "strong": False},
    "CTGAN / TVAE": {"pattern": r"ctgan|tvae|ctab-gan\+?|tablegan", "type": "GAN tabulaire", "strong": True},
    "GAN": {"pattern": r"w?gans?|generative adversarial networks?", "type": "Algorithme", "strong": False},
    "Modèles de diffusion": {"pattern": r"diffusion[ -](?:based )?(?:probabilistic )?models?|tabddpm|tabsyn|latent diffusion|tabular diffusion|flow matching", "type": "Algorithme", "strong": False},
    "LLM": {"pattern": r"llms?|large language models?", "type": "Algorithme", "strong": False},
    "VAE": {"pattern": r"vaes?|variational auto-?encoders?", "type": "Algorithme", "strong": False},
    "Copules": {"pattern": r"copulas?", "type": "Algorithme", "strong": False},
    "SMOTE": {"pattern": r"smote", "type": "Augmentation", "strong": True},
}

METRICS = {
    "Confidentialité différentielle": r"differential(?:ly)? priva(?:cy|te)",
    "Inférence d'appartenance": r"membership[ -]inference",
    "Réidentification": r"re-?identif\w+",
    "Distance au plus proche (DCR)": r"dcr|distance to (?:the )?closest record|nearest[ -]neighbou?r distance",
    "k-anonymat": r"k-anonymity|l-diversity|t-closeness",
    "Entraîner sur synthétique, tester sur réel (TSTR)": r"tstr|train(?:ed|ing)? on synthetic",
    "Fidélité statistique": r"(?:statistical|distributional) (?:fidelity|similarity|accuracy)|fidelity",
    "Distance de Wasserstein": r"wasserstein",
    "Divergence JS / KL": r"jensen-shannon|kullback-leibler|kl[ -]divergence",
    "Test de Kolmogorov-Smirnov": r"kolmogorov-smirnov|ks[ -](?:test|statistic)",
    "FID": r"fid|fr[ée]chet inception",
}

SECTORS = {
    "Santé": r"health\w*|patients?|clinical\w*|medical\w*|medicine|hospitals?|ehrs?|biomedical|disease|cancer|drug",
    "Banque et finance": r"banks?|banking|financ\w+|fraud\w*|credit|payments?|anti-money laundering|trading",
    "Assurance": r"insur\w+|actuar\w+|underwriting",
    "Télécoms": r"telecom\w*|telco|mobile networks?|5g|6g|cellular",
}

# Texte de référence : le profil auquel chaque article est comparé (TF-IDF)
SUBJECT_PROFILE = """
synthetic data generation tabular data synthetic datasets artificial data generator platform
statistical properties of real data fidelity utility privacy anonymization re-identification risk
membership inference differential privacy synthetic patients health records banking insurance telecom
data augmentation training data class imbalance oversampling generative adversarial network GAN CTGAN
diffusion model for tabular structured data variational autoencoder large language model generated data
synthetic data quality evaluation benchmark synthetic time series relational database test data
"""

SOURCES = [
    # nom, type, URL ou requête, fiabilité
    ("arXiv : données tabulaires synthétiques", "arXiv",
     '(abs:"synthetic data" OR abs:"synthetic tabular") AND abs:tabular', 5),
    ("arXiv : confidentialité des données synthétiques", "arXiv",
     'abs:"synthetic data" AND (abs:privacy OR abs:"membership inference" OR abs:"re-identification")', 5),
    ("arXiv : secteurs régulés", "arXiv",
     'abs:"synthetic data" AND (abs:healthcare OR abs:patient OR abs:banking OR abs:insurance OR abs:telecom OR abs:fraud)', 5),
    ("arXiv : data augmentation", "arXiv",
     'ti:"data augmentation" OR (abs:"data augmentation" AND abs:tabular)', 5),
    ("Crossref : synthetic tabular data", "Crossref", "synthetic tabular data generation privacy", 4),
    ("GitHub : SDV", "RSS", "https://github.com/sdv-dev/SDV/releases.atom", 5),
    ("GitHub : MOSTLY AI", "RSS", "https://github.com/mostly-ai/mostlyai/releases.atom", 5),
    ("GitHub : YData Synthetic", "RSS", "https://github.com/ydataai/ydata-synthetic/releases.atom", 5),
    ("GitHub : Gretel Synthetics", "RSS", "https://github.com/gretelai/gretel-synthetics/releases.atom", 5),
    ("Google News : plateformes", "RSS",
     "https://news.google.com/rss/search?q=%22synthetic+data%22+(Gretel+OR+%22MOSTLY+AI%22+OR+YData+OR+Tonic.ai+OR+NVIDIA)&hl=en-US&gl=US&ceid=US:en", 3),
    ("Google News : banque et assurance", "RSS",
     "https://news.google.com/rss/search?q=%22synthetic+data%22+(bank+OR+insurance+OR+fraud)&hl=en-US&gl=US&ceid=US:en", 3),
    ("Google News : santé", "RSS",
     "https://news.google.com/rss/search?q=%22synthetic+data%22+(healthcare+OR+patient+OR+clinical)&hl=en-US&gl=US&ceid=US:en", 3),
    ("Google News : télécoms", "RSS",
     "https://news.google.com/rss/search?q=%22synthetic+data%22+(telecom+OR+5G+OR+operator)&hl=en-US&gl=US&ceid=US:en", 3),
    ("Blog MOSTLY AI", "Website", "https://mostly.ai/blog", 3),
    ("Blog DataCebo (SDV)", "Website", "https://datacebo.com/blog/", 3),
    ("Blog Tonic.ai", "Website", "https://www.tonic.ai/blog", 3),
]
