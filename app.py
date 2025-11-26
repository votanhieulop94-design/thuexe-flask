from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session
from werkzeug.utils import secure_filename
from openpyxl import Workbook, load_workbook
import json, os, math

app = Flask(__name__)
app.secret_key = "hieu_hai_secret"

CARS_FILE = "cars.json"
UPLOAD_FOLDER = "static/car_images"
ALLOWED = {"png", "jpg", "jpeg"}

# ===========================
# HELPER
# ===========================
def allowed_img(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED

def load_cars():
    if not os.path.exists(CARS_FILE):
        return []
    with open(CARS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_cars(cars):
    with open(CARS_FILE, "w", encoding="utf-8") as f:
        json.dump(cars, f, ensure_ascii=False, indent=2)

def distance(lat1, lon1, lat2, lon2):
    R = 6371
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat/2)**2 +
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
         math.sin(dlon/2)**2)
    return 2 * R * math.asin(math.sqrt(a))

# ===========================
# LOGIN (superadmin + staff)
# ===========================
@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        user = request.form["username"]
        pw = request.form["password"]

        if user == "admin" and pw == "123":
            session["admin"] = True
            session["role"] = "superadmin"
            return redirect(url_for("manage_cars"))

        if user == "staff" and pw == "123":
            session["admin"] = True
            session["role"] = "staff"
            return redirect(url_for("manage_cars"))

        flash("Sai tài khoản hoặc mật khẩu!", "error")

    return render_template("login.html")

@app.route("/admin/logout")
def admin_logout():
    session.clear()
    return redirect(url_for("admin_login"))

# ===========================
# CLIENT PAGE
# ===========================
@app.route("/")
def index():
    cars = load_cars()
    return render_template("index.html", cars=cars)

# ===========================
# API realtime
# ===========================
@app.route("/api/get_cars")
def get_cars():
    return jsonify(load_cars())

@app.route("/api/find_nearby", methods=["POST"])
def find_nearby():
    data = request.json
    lat = float(data["lat"])
    lng = float(data["lng"])
    radius = float(data["radius"])

    res = []
    for c in load_cars():
        d = distance(lat, lng, c["lat"], c["lng"])
        if d <= radius:
            c2 = c.copy()
            c2["distance_km"] = round(d, 2)
            res.append(c2)

    res.sort(key=lambda x: x["distance_km"])
    return jsonify(res)

# ===========================
# MANAGE CARS
# ===========================
@app.route("/manage-cars", methods=["GET", "POST"])
def manage_cars():
    if "admin" not in session:
        return redirect(url_for("admin_login"))

    cars = load_cars()

    # ----- ADD CAR -----
    if request.method == "POST":
        # Staff can only add
        if session["role"] not in ["superadmin", "staff"]:
            return "Không có quyền", 403

        img = request.files.get("image")
        filename = None

        if img and allowed_img(img.filename):
            filename = secure_filename(img.filename)
            img.save(os.path.join(UPLOAD_FOLDER, filename))
        else:
            filename = "default.png"

        new_id = max([c["id"] for c in cars], default=0) + 1

        new_car = {
            "id": new_id,
            "code": request.form["code"],
            "name": request.form["name"],
            "description": request.form["description"],
            "tags": [t.strip() for t in request.form["tags"].split(",")],
            "price_per_day": int(request.form["price_per_day"]),
            "status": request.form["status"],
            "lat": float(request.form["lat"]),
            "lng": float(request.form["lng"]),
            "address": request.form["address"],
            "image": filename
        }

        cars.append(new_car)
        save_cars(cars)
        flash("Thêm xe thành công!", "success")
        return redirect(url_for("manage_cars"))

    return render_template("manage_cars.html", cars=cars, role=session["role"])

# ===========================
# DELETE CAR (superadmin only)
# ===========================
@app.route("/admin/delete/<int:car_id>")
def delete_car(car_id):
    if "admin" not in session or session["role"] != "superadmin":
        return "Bạn không có quyền xoá xe!", 403

    cars = load_cars()
    cars = [c for c in cars if c["id"] != car_id]
    save_cars(cars)
    flash("Xóa xe thành công!", "success")
    return redirect(url_for("manage_cars"))

# ===========================
# EDIT CAR (superadmin only)
# ===========================
@app.route("/admin/edit/<int:car_id>", methods=["GET", "POST"])
def edit_car(car_id):
    if "admin" not in session or session["role"] != "superadmin":
        return "Không có quyền sửa xe!", 403

    cars = load_cars()
    car = next((c for c in cars if c["id"] == car_id), None)

    if not car:
        return "Xe không tồn tại", 404

    if request.method == "POST":
        car["name"] = request.form["name"]
        car["code"] = request.form["code"]
        car["description"] = request.form["description"]
        car["tags"] = [x.strip() for x in request.form["tags"].split(",")]
        car["price_per_day"] = int(request.form["price_per_day"])
        car["status"] = request.form["status"]
        car["lat"] = float(request.form["lat"])
        car["lng"] = float(request.form["lng"])
        car["address"] = request.form["address"]

        img = request.files.get("image")
        if img and allowed_img(img.filename):
            filename = secure_filename(img.filename)
            img.save(os.path.join(UPLOAD_FOLDER, filename))
            car["image"] = filename

        save_cars(cars)
        flash("Sửa xe thành công!", "success")
        return redirect(url_for("manage_cars"))

    return render_template("edit_car.html", car=car)

# ===========================
# RUN
# ===========================
if __name__ == "__main__":
    app.run(debug=True)

# admin 
# http://127.0.0.1:5000/admin/login
# username : admin
# password : 123
#                                      python app.py

# Username: admin
# Password: 123
# Quyền: superadmin

# Username: staff
# Password: 123
# Quyền: staff
