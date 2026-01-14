import pandas as pd

data = [
    {
        "Authors": "Smith, J., Doe, J.",
        "Article Title": "A Study on Tak Screening",
        "Abstract": "This is a study about how to screen papers efficiently. We discuss methods and tools.",
        "Publication Year": 2023,
        "DOI": "10.1000/182"
    },
    {
        "Authors": "Johnson, A.",
        "Article Title": "The Impact of AI on Screening",
        "Abstract": "AI tools can automate the screening process. This paper reviews current state of the art.",
        "Publication Year": 2024,
        "DOI": "10.1016/j.ai.2024.01.001"
    },
    {
        "Authors": "Brown, B., White, W.",
        "Article Title": "Challenges in Systematic Reviews",
        "Abstract": "Systematic reviews are time consuming. We analyze the bottlenecks.",
        "Publication Year": 2022,
        "DOI": "10.1234/example.doi"
    },
    {
        "Authors": "Davis, C.",
        "Article Title": "Streamlit for Data Science",
        "Abstract": "Streamlit allows rapid prototyping of data apps.",
        "Publication Year": 2021,
        "DOI": "10.5555/streamlit.guide"
    }
]

df = pd.DataFrame(data)

# Add decision columns
df["user 1"] = ""
df["user 2"] = ""
df["Final Decision (TAK)"] = ""

df.to_excel("sample_papers.xlsx", index=False)
print("sample_papers.xlsx created successfully.")
