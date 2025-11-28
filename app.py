from flask import Flask, render_template, request, redirect, url_for, session
from db_config import get_connection
from datetime import datetime

app = Flask(__name__)
app.secret_key = "narvaezdeveloper123"

# ------------------------ PAGINA PRINCIPAL -------------------------
@app.route('/')
def index():
    return render_template('index.html')

# ==========================
#  INVENTARIO PRINCIPAL
# ==========================
@app.route('/inventario')
def inventario():
    DAYS_TO_EXPIRE = 30
    LOW_STOCK_THRESHOLD = 5
    ITEMS_PER_PAGE = 25

    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', "", type=str)

    db = get_connection()
    cursor = db.cursor()

    # ------------------------------------
    # FILTRO DE BÚSQUEDA SOLO PARA TABLA
    # ------------------------------------
    search_query = ""
    params = []

    if search:
        search_query = "WHERE nombre LIKE %s OR codigo LIKE %s"
        params.append(f"%{search}%")
        params.append(f"%{search}%")

    # Contar registros para paginación
    cursor.execute(f"SELECT COUNT(*) FROM inventario {search_query}", params)
    total_items = cursor.fetchone()[0]

    total_pages = (total_items + ITEMS_PER_PAGE - 1) // ITEMS_PER_PAGE
    offset = (page - 1) * ITEMS_PER_PAGE

    # ------------------------------------
    # INVENTARIO (PAGINADO)
    # ------------------------------------
    cursor.execute(
        f"""
        SELECT id, codigo, nombre, cantidad, precio, fecha_caducidad
        FROM inventario
        {search_query}
        ORDER BY id DESC
        LIMIT %s OFFSET %s
        """,
        params + [ITEMS_PER_PAGE, offset]
    )
    productos = cursor.fetchall()

    # ------------------------------------
    # PRÓXIMOS A VENCER
    # NO se filtra, siempre muestra todos
    # ------------------------------------
    cursor.execute("""
        SELECT id, codigo, nombre, cantidad, precio, fecha_caducidad
        FROM inventario
        WHERE fecha_caducidad IS NOT NULL
          AND fecha_caducidad <= DATE_ADD(CURDATE(), INTERVAL %s DAY)
        ORDER BY fecha_caducidad ASC
    """, (DAYS_TO_EXPIRE,))
    proximos = cursor.fetchall()

    # ------------------------------------
    # BAJO STOCK
    # NO se filtra
    # ------------------------------------
    cursor.execute("""
        SELECT id, codigo, nombre, cantidad, precio, fecha_caducidad
        FROM inventario
        WHERE cantidad <= %s
        ORDER BY cantidad ASC
    """, (LOW_STOCK_THRESHOLD,))
    bajo_stock = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template(
        'inventario.html',
        productos=productos,
        expiring_products=proximos,
        low_stock_products=bajo_stock,
        page=page,
        total_pages=total_pages,
        search=search
    )


# ==========================
#  AGREGAR PRODUCTO
# ==========================
@app.route('/inventario/agregar', methods=['GET', 'POST'])
def agregar_producto():
    if request.method == 'POST':
        codigo = request.form['codigo']
        nombre = request.form['nombre']
        cantidad = request.form['cantidad']
        precio = request.form['precio']
        fecha_cad = request.form['fecha_caducidad']

        if fecha_cad == "":
            fecha_cad = None

        db = get_connection()
        cursor = db.cursor()

        sql = """
        INSERT INTO inventario (codigo, nombre, cantidad, precio, fecha_caducidad)
        VALUES (%s, %s, %s, %s, %s)
        """
        valores = (codigo, nombre, cantidad, precio, fecha_cad)

        cursor.execute(sql, valores)
        db.commit()

        cursor.close()
        db.close()

        return redirect(url_for('inventario'))

    return render_template('agregar_producto.html')


# ==========================
#  EDITAR PRODUCTO
# ==========================
@app.route('/inventario/editar/<int:id>', methods=['GET', 'POST'])
def editar_producto(id):
    db = get_connection()
    cursor = db.cursor()

    cursor.execute(
        "SELECT id, codigo, nombre, cantidad, precio, fecha_caducidad FROM inventario WHERE id = %s",
        (id,)
    )
    producto = cursor.fetchone()

    if not producto:
        return "Producto no encontrado", 404

    if request.method == 'POST':
        codigo = request.form['codigo']
        nombre = request.form['nombre']
        cantidad = request.form['cantidad']
        precio = request.form['precio']
        fecha_cad = request.form['fecha_caducidad']

        if fecha_cad == "":
            fecha_cad = None

        sql = """
            UPDATE inventario
            SET codigo=%s, nombre=%s, cantidad=%s, precio=%s, fecha_caducidad=%s
            WHERE id=%s
        """
        valores = (codigo, nombre, cantidad, precio, fecha_cad, id)

        cursor.execute(sql, valores)
        db.commit()

        cursor.close()
        db.close()
        return redirect(url_for('inventario'))

    cursor.close()
    db.close()
    return render_template("editar_producto.html", producto=producto)


# ==========================
#  ELIMINAR PRODUCTO
# ==========================
@app.route('/inventario/eliminar/<int:id>')
def eliminar_producto(id):
    db = get_connection()
    cursor = db.cursor()

    cursor.execute("DELETE FROM inventario WHERE id = %s", (id,))
    db.commit()

    cursor.close()
    db.close()

    return redirect(url_for('inventario'))

# ------------------------ VENTAS -------------------------
from flask import session
from datetime import datetime

# ==========================================
#  LISTADO DE VENTAS
# ==========================================
@app.route('/ventas')
def ventas():
    db = get_connection()
    cursor = db.cursor()

    cursor.execute("SELECT id, fecha, total FROM ventas ORDER BY id DESC")
    ventas = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template("ventas.html", ventas=ventas)

@app.route("/ventas/buscar-producto/<codigo>")
def buscar_producto(codigo):
    db = get_connection()
    cursor = db.cursor()

    cursor.execute("""
        SELECT codigo, nombre, precio, cantidad
        FROM inventario
        WHERE codigo = %s
    """, (codigo,))

    prod = cursor.fetchone()

    cursor.close()
    db.close()

    if not prod:
        return {"error": True}

    return {
        "error": False,
        "codigo": prod[0],
        "nombre": prod[1],
        "precio": float(prod[2]),
        "stock": prod[3]
    }

# ==========================================
#  NUEVA VENTA (CARRITO)
# ==========================================
@app.route('/ventas/nueva')
def nueva_venta():

    # Si no existe carrito, crearlo
    if "carrito" not in session:
        session["carrito"] = []

    db = get_connection()
    cursor = db.cursor()

    cursor.execute("SELECT codigo, nombre, precio, cantidad FROM inventario ORDER BY nombre ASC")
    productos = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template("nueva_venta.html", productos=productos, carrito=session["carrito"])


# ==========================================
#  AGREGAR ITEM AL CARRITO
# ==========================================
@app.route('/ventas/agregar-item', methods=['POST'])
def agregar_item():
    codigo = request.form['codigo']
    cantidad = int(request.form['cantidad'])

    db = get_connection()
    cursor = db.cursor()

    cursor.execute("SELECT codigo, nombre, precio, cantidad FROM inventario WHERE codigo=%s", (codigo,))
    prod = cursor.fetchone()
    cursor.close()
    db.close()

    if not prod:
        return "Producto no encontrado"

    codigo, nombre, precio, stock_actual = prod

    if cantidad > stock_actual:
        return f"No hay suficiente stock. Disponible: {stock_actual}"

    subtotal = float(precio) * cantidad

    item = {
        "codigo": codigo,
        "nombre": nombre,
        "precio": float(precio),
        "cantidad": cantidad,
        "subtotal": subtotal
    }

    # Inicializar carrito si no existe
    if "carrito" not in session:
        session["carrito"] = []

    # Agregar item
    carrito = session["carrito"]
    carrito.append(item)
    session["carrito"] = carrito

    return redirect(url_for("nueva_venta"))


# ==========================================
#  QUITAR ITEM DEL CARRITO
# ==========================================
@app.route('/ventas/quitar-item/<int:index>')
def quitar_item(index):

    if "carrito" in session:
        carrito = session["carrito"]
        if 0 <= index < len(carrito):
            carrito.pop(index)
            session["carrito"] = carrito

    return redirect(url_for("nueva_venta"))


# ==========================================
#  FINALIZAR VENTA
# ==========================================
@app.route('/ventas/finalizar', methods=['POST'])
def finalizar_venta():
    if "carrito" not in session or len(session["carrito"]) == 0:
        return "El carrito está vacío"

    carrito = session["carrito"]
    total = sum(item["subtotal"] for item in carrito)

    recibido = float(request.form["recibido"])
    vuelto = recibido - total

    if vuelto < 0:
        return f"El cliente no ha dado suficiente dinero. Falta C${abs(vuelto)}"

    # Guardar encabezado
    db = get_connection()
    cursor = db.cursor()

    cursor.execute("INSERT INTO ventas (fecha, total) VALUES (%s, %s)", 
                   (datetime.now(), total))
    venta_id = cursor.lastrowid

    # Guardar detalle + descontar inventario
    for item in carrito:
        cursor.execute("""
            INSERT INTO detalle_venta
            (venta_id, codigo, nombre, cantidad, precio_unitario, subtotal)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (
            venta_id,
            item["codigo"],
            item["nombre"],
            item["cantidad"],
            item["precio"],
            item["subtotal"]
        ))

        cursor.execute("""
            UPDATE inventario
            SET cantidad = cantidad - %s
            WHERE codigo = %s
        """, (item["cantidad"], item["codigo"]))

    db.commit()
    cursor.close()
    db.close()

    session.pop("carrito", None)

    # --- ABRIR TICKET EN OTRA PESTAÑA Y DEVOLVER AL HISTORIAL ---
    ticket_url = url_for("ticket_venta", id=venta_id, recibido=recibido, vuelto=vuelto)

    return f"""
    <script>
        window.open('{ticket_url}', '_blank');
        window.location.href = '/ventas';
    </script>
    """


# ==========================================
#  DETALLE DE UNA VENTA
# ==========================================
@app.route('/ventas/<int:id>')
def detalle_venta(id):
    db = get_connection()
    cursor = db.cursor()

    # Obtener encabezado
    cursor.execute("SELECT id, fecha, total FROM ventas WHERE id=%s", (id,))
    venta = cursor.fetchone()

    # Obtener detalle
    cursor.execute("""
        SELECT codigo, nombre, cantidad, precio_unitario, subtotal
        FROM detalle_venta
        WHERE venta_id=%s
    """, (id,))
    detalle = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template("detalle_venta.html", venta=venta, detalle=detalle)

@app.route('/ventas/ticket/<int:id>')
def ticket_venta(id):
    recibido = float(request.args.get("recibido"))
    vuelto = float(request.args.get("vuelto"))

    db = get_connection()
    cursor = db.cursor()

    # Encabezado
    cursor.execute("SELECT id, fecha, total FROM ventas WHERE id=%s", (id,))
    venta = cursor.fetchone()

    # Detalle
    cursor.execute("""
        SELECT codigo, nombre, cantidad, precio_unitario, subtotal
        FROM detalle_venta
        WHERE venta_id=%s
    """, (id,))
    detalle = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template(
        "ticket.html", 
        venta=venta, 
        detalle=detalle,
        recibido=recibido,
        vuelto=vuelto
    )

# -------------------------------------------------------------------
if __name__ == "__main__":
    app.run(debug=True)
