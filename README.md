# 🐾 Sistema de Inventario y Ventas  
Aplicación web desarrollada en **Flask + MySQL**, totalmente dockerizada para fácil instalación y despliegue.  
Incluye módulos de **Inventario**, **Ventas**, **Carrito**, **Ticket térmico**, **Control de caducidad**, y **Notificaciones de bajo stock**.

---

## 🚀 Tecnologías Utilizadas
- **Python 3.11**
- **Flask**
- **MySQL 8**
- **Docker & Docker Compose**
- **Bootstrap 5**
- **Gunicorn**
- **mysql-connector-python**

---

## 📦 Funcionalidades Principales
### ✔ Inventario
- Agregar, editar y eliminar productos  
- Buscar productos por nombre o código  
- Notificaciones:
  - Productos **próximos a vencer**
  - Productos con **bajo stock**
- Paginación de 25 productos por página  
- Campos:
  - Código
  - Nombre
  - Cantidad
  - Precio
  - Fecha de caducidad (opcional)

### ✔ Ventas
- POS sencillo para registrar ventas
- Agregar productos al carrito por **código**
- Calcular totales en tiempo real
- Registrar monto recibido y calcular **vuelto**
- Registrar la venta en las tablas:
  - `ventas`
  - `detalle_venta`
- Generación automática de **ticket** (en ventana nueva)

### ✔ Ticket de Venta
- Muestra productos, cantidades, precios y subtotal  
- Total pagado y vuelto  
- Imprimible en **impresora térmica**  

---

## 🐳 Instalación con Docker (Modo Recomendado)

### 📌 Requisitos previos
- **Docker Desktop** instalado
- **Git** (opcional)

---

## ▶️ Cómo iniciar el proyecto

1. Clonar o descargar el proyecto:
   ```bash
   git clone <url-del-repositorio>
   cd vet_system
