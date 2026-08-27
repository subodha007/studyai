from sklearn.linear_model import LinearRegression
import numpy as np

def predict_score(study_hours_list, scores_list):
    """Given past study hours and scores, predict next score."""
    X = np.array(study_hours_list).reshape(-1, 1)
    y = np.array(scores_list)
    model = LinearRegression().fit(X, y)
    next_hours = study_hours_list[-1] + 2  # assume 2 more hours
    return round(model.predict([[next_hours]])[0], 1)