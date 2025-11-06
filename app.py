from flask import Flask, jsonify, request
import pandas as pd
import math
import logging
from pathlib import Path

app = Flask(__name__)

LOG_DIR = Path("logs")
LOG_DIR.mkdir(exist_ok=True)

logging.basicConfig(
    filename=LOG_DIR / "app.log",
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)

CSV_PATH = "friends_data.csv"

@app.route("/")
def home():
    return "TRUE"

# CSV TO JSON WITH PAGINATION
@app.route("/characters")
def get_characters():
    df = pd.read_csv(CSV_PATH)

    page = request.args.get("page", default=1, type=int)
    per_page = 10  # fixed

    if page < 1 or per_page < 1:
        app.logger.error(f"Invalid pagination request: page={page}, per_page={per_page}")
        return jsonify({"error": "page and per_page must be positive integers"}), 400
    else:
        start = (page - 1) * per_page
        end = start + per_page
        total = len(df)
        total_pages = math.ceil(total / per_page)

        items = df.iloc[start:end].to_dict(orient="records")

        return jsonify({
            "page": page,
            "total_pages": total_pages,
            "per_page": per_page,
            "data": items
        })


# SEARCH CHARACTER
@app.route("/characters/search")
def search_character():
    name = request.args.get("first_name")
    if not name:
        return jsonify({"error": "Please provide a first_name query parameter."}), 400
    
    df = pd.read_csv(CSV_PATH)
    mask = df["first_name"].str.contains(name, case=False, na=False)
    results = df[mask]
    return jsonify(results.to_dict(orient="records"))

# PUT UPDATE CHARACTER
@app.route("/characters/<int:char_id>", methods=["PUT"])
def update_character(char_id):
    df = pd.read_csv(CSV_PATH)

    if char_id not in df["id"].values:
        logging.warning("Update failed. id=%s not found", char_id)
        return jsonify({"error": f"Character with id {char_id} not found"}), 404

    if not request.is_json:
        return jsonify({"error": "Request must be JSON"}), 400

    data = request.get_json()

    for key, value in data.items():
        if key in df.columns:
            df.loc[df["id"] == char_id, key] = value

    df.to_csv(CSV_PATH, index=False)

    logging.info("Updated character id=%s with %s", char_id, data)
    updated = df[df["id"] == char_id].to_dict(orient="records")[0]
    return jsonify({"updated": updated}), 200

# DELETE CHARACTER
@app.route("/characters/<int:char_id>", methods=["DELETE"])
def delete_character(char_id):
    df = pd.read_csv(CSV_PATH)

    if char_id not in df["id"].values:
        logging.warning("Delete failed. id=%s not found", char_id)
        return jsonify({"error": f"Character with id {char_id} not found"}), 404

    df = df[df["id"] != char_id]
    df.to_csv(CSV_PATH, index=False)

    logging.info("Deleted character id=%s", char_id)
    return "", 204

# ERROR HANDLERS
@app.errorhandler(400)
def bad_request(e):
    logging.warning("400: %s", e.description if hasattr(e, "description") else e)
    return jsonify({"error": "bad_request", "message": str(e)}), 400

@app.errorhandler(404)
def not_found(e):
    logging.warning("404: %s", e.description if hasattr(e, "description") else e)
    return jsonify({"error": "not_found", "message": str(e)}), 404

@app.errorhandler(500)
def server_error(e):
    logging.exception("500: %s", e)
    return jsonify({"error": "server_error", "message": "Something went wrong"}), 500
    
        
if __name__ == "__main__":
    app.run(debug=True)
