import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
import pickle

# Load dataset
df = pd.read_csv('waterQualityPrediction.csv')

# Replace non-numeric errors like "#NUM!" with NaN
df.replace('#NUM!', pd.NA, inplace=True)

# Convert all columns to numeric where possible
for col in df.columns:
    df[col] = pd.to_numeric(df[col], errors='coerce')

# Drop rows with any NaN
df.dropna(inplace=True)

# Features (X) and target (y)
X = df[[ 'aluminium', 'ammonia', 'arsenic', 'barium', 'cadmium', 'chloramine', 
    'chromium', 'copper', 'flouride', 'bacteria', 'viruses', 'lead', 
    'nitrates', 'nitrites', 'mercury', 'perchlorate', 'radium', 
    'selenium', 'silver', 'uranium']]
y = df['is_safe']


# Split and train
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
model = RandomForestClassifier()
model.fit(X_train, y_train)

# Save the trained model
pickle.dump(model, open('model.pkl', 'wb'))

print("✅ Model trained and saved as model.pkl")
