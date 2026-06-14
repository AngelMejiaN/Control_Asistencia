import telebot
import calendar
import logging # <--- Importamos logging
from datetime import datetime, timedelta, date
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove
from telebot.apihelper import ApiTelegramException

from .config import Config
from .data_manager import DataManager
# TODO(T2-T8): StatsEngine fue reemplazado por funciones de módulo en stats_engine.
# Las llamadas a self.stats.calcular_faltas_y_salidas deben migrarse a calcular_metricas.
import src.stats_engine as _stats_engine

# Logger del bot
logger = logging.getLogger("BotInterface")

# --- CONSTANTES ---
SEDES_DISPONIBLES = [
    "San Eugenio",
    "Callao",
    "Lima",
    "Cañete",
    "Pisco",
    "Ica",
    "Trujillo",
    "Huancayo"
]

# --- HELPER CALENDARIO (Sin cambios) ---
class CalendarHelper:
    @staticmethod
    def create_calendar(year=None, month=None):
        now = datetime.now()
        if year is None: year = now.year
        if month is None: month = now.month
        
        markup = InlineKeyboardMarkup(row_width=7)
        markup.row(InlineKeyboardButton(f"{calendar.month_name[month]} {year}", callback_data="ignore"))
        days = ["L", "M", "M", "J", "V", "S", "D"]
        markup.row(*[InlineKeyboardButton(d, callback_data="ignore") for d in days])
        
        month_calendar = calendar.monthcalendar(year, month)
        today = now.date()
        
        for week in month_calendar:
            row_buttons = []
            for day in week:
                if day == 0:
                    row_buttons.append(InlineKeyboardButton(" ", callback_data="ignore"))
                else:
                    current_date = date(year, month, day)
                    if current_date > today:
                        row_buttons.append(InlineKeyboardButton("🔒", callback_data="ignore"))
                    else:
                        row_buttons.append(InlineKeyboardButton(str(day), callback_data=f"CAL_{year}_{month}_{day}"))
            markup.row(*row_buttons)
            
        prev_date = date(year, month, 1) - timedelta(days=1)
        next_date = date(year, month, 28) + timedelta(days=5)
        
        nav_buttons = []
        nav_buttons.append(InlineKeyboardButton("⬅️", callback_data=f"NAV_{prev_date.year}_{prev_date.month}"))
        nav_buttons.append(InlineKeyboardButton("🏠 Menú", callback_data="ir_inicio"))
        if (now.year > year) or (now.year == year and now.month > month):
             nav_buttons.append(InlineKeyboardButton("➡️", callback_data=f"NAV_{next_date.year}_{next_date.month}"))
        markup.row(*nav_buttons)
        return markup

# --- CLASE PRINCIPAL ---
class AttendanceBot:
    def __init__(self):
        self.bot = telebot.TeleBot(Config.TOKEN)
        self.data_manager = DataManager()
        self.stats = None  # TODO: migrar a funciones de módulo en stats_engine
        self.sessions = {}
        self._register_handlers()

    def _register_handlers(self):
        self.bot.message_handler(commands=['start'])(self.mostrar_boton_inicio)
        self.bot.message_handler(func=lambda m: m.text == "🔐 Iniciar Sesión")(self.iniciar_login)
        self.bot.callback_query_handler(func=lambda call: True)(self.manejar_callbacks)

    # ---------------------------------------------------------
    # SESIONES
    # ---------------------------------------------------------
    def _sesion_valida(self, chat_id, message_id_to_delete=None):
        if chat_id not in self.sessions: return False
        datos = self.sessions[chat_id]
        if not datos.get('auth', False): return False
            
        last_active = datos.get('last_active')
        if not last_active: return False

        if (datetime.now() - last_active) > timedelta(minutes=3):
            self.cerrar_sesion(chat_id, motivo="inactividad", message_id=message_id_to_delete)
            return False
        
        self.sessions[chat_id]['last_active'] = datetime.now()
        return True

    def cerrar_sesion(self, chat_id, motivo="manual", message_id=None):
        user = self.sessions.get(chat_id, {}).get('user_info', 'Desconocido')
        logger.info(f"Cerrando sesión para {user} (Motivo: {motivo})")
        
        self.sessions.pop(chat_id, None)
        
        if message_id:
            try: self.bot.delete_message(chat_id, message_id)
            except: pass

        if motivo == "inactividad":
            self.bot.send_message(chat_id, "💤 **Sesión cerrada por inactividad.**", parse_mode="Markdown")
        else:
            self.bot.send_message(chat_id, "👋 **¡Hasta luego!**", parse_mode="Markdown")
        
        self.mostrar_boton_inicio_obj(chat_id)

    def mostrar_boton_inicio(self, message):
        self.mostrar_boton_inicio_obj(message.chat.id)

    def mostrar_boton_inicio_obj(self, chat_id):
        markup = ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
        markup.add(KeyboardButton("🔐 Iniciar Sesión"))
        self.bot.send_message(chat_id, "👇", reply_markup=markup)

    # ---------------------------------------------------------
    # LOGIN
    # ---------------------------------------------------------
    def iniciar_login(self, message):
        self.sessions.pop(message.chat.id, None)
        self.sessions[message.chat.id] = {'auth': False}
        markup = ReplyKeyboardRemove()
        msg = self.bot.send_message(message.chat.id, "🔒 **SISTEMA BSA**\nIngrese su usuario:", parse_mode="Markdown", reply_markup=markup)
        self.bot.register_next_step_handler(msg, self.capturar_usuario)

    def capturar_usuario(self, message):
        if not message.text: return
        if message.chat.id not in self.sessions:
            self.mostrar_boton_inicio_obj(message.chat.id)
            return
        self.sessions[message.chat.id]['user_tmp'] = message.text.strip()
        msg = self.bot.send_message(message.chat.id, "🔑 Ingrese su contraseña:")
        self.bot.register_next_step_handler(msg, self.verificar_credenciales)

    def verificar_credenciales(self, message):
        chat_id = message.chat.id
        if not message.text: return
        if chat_id not in self.sessions or 'user_tmp' not in self.sessions[chat_id]:
            self.mostrar_boton_inicio_obj(chat_id)
            return

        # --- UX: MOSTRAR QUE ESTÁ "PENSANDO" ---
        self.bot.send_chat_action(chat_id, 'typing') 
        
        usuario = self.sessions[chat_id].get('user_tmp')
        clave = message.text.strip()
        
        try: self.bot.delete_message(chat_id, message.message_id)
        except: pass

        es_valido, resultado = self.data_manager.validar_credenciales(usuario, clave)

        if es_valido:
            self.sessions[chat_id] = {
                'auth': True,
                'last_active': datetime.now(),
                'user_info': resultado,
                'periodo': 'mes',
                'fecha_ver': datetime.now().date(),
                'sede': None  # Se asignará al seleccionar sede
            }
            logger.info(f"Credenciales validadas: {resultado} (ID: {chat_id})")
            self.bot.send_message(chat_id, f"👋 **Bienvenido, {resultado}**", parse_mode="Markdown")
            self.mostrar_menu_sedes(chat_id)
        else:
            self.sessions.pop(chat_id, None)
            self.bot.send_message(chat_id, f"❌ {resultado}")
            self.mostrar_boton_inicio_obj(chat_id)

    # ---------------------------------------------------------
    # SELECCIÓN DE SEDE
    # ---------------------------------------------------------
    def mostrar_menu_sedes(self, chat_id):
        """
        Muestra el menú de selección de sede al usuario.

        Args:
            chat_id: ID del chat de Telegram
        """
        if not self._sesion_valida(chat_id): return

        markup = InlineKeyboardMarkup(row_width=2)
        botones = [
            InlineKeyboardButton(sede, callback_data=f"sede_{sede.replace(' ', '_')}")
            for sede in SEDES_DISPONIBLES
        ]
        markup.add(*botones)

        self.bot.send_message(
            chat_id,
            "🏢 **Seleccione su Sede:**",
            reply_markup=markup,
            parse_mode="Markdown"
        )

    # ---------------------------------------------------------
    # NAVEGACIÓN
    # ---------------------------------------------------------
    def mostrar_menu_principal(self, chat_id):
        """
        Muestra el menú principal con las opciones disponibles.

        Args:
            chat_id: ID del chat de Telegram
        """
        if not self._sesion_valida(chat_id): return

        sede_actual = self.sessions[chat_id].get('sede', 'No seleccionada')

        markup = InlineKeyboardMarkup(row_width=2)
        markup.add(
            InlineKeyboardButton("📋 Marcación", callback_data="menu_sel_fecha"),
            InlineKeyboardButton("📊 Reportes", callback_data="menu_reportes")
        )
        markup.add(
            InlineKeyboardButton("🔄 Cambiar Sede", callback_data="accion_cambiar_sede")
        )
        markup.add(
            InlineKeyboardButton("👋 Salir", callback_data="accion_salir")
        )

        mensaje = f"🏠 **Menú Principal**\n📍 Sede actual: **{sede_actual}**\n\nSeleccione una opción:"
        self.bot.send_message(chat_id, mensaje, reply_markup=markup, parse_mode="Markdown")

    def mostrar_menu_continuar(self, chat_id):
        """
        Muestra el menú de continuación después de una consulta.

        Args:
            chat_id: ID del chat de Telegram
        """
        markup = InlineKeyboardMarkup(row_width=2)
        markup.add(
            InlineKeyboardButton("🔄 Otra Consulta", callback_data="ir_inicio_limpio"),
            InlineKeyboardButton("🏢 Cambiar Sede", callback_data="accion_cambiar_sede")
        )
        markup.add(
            InlineKeyboardButton("👋 Salir", callback_data="accion_salir")
        )
        self.bot.send_message(chat_id, "🤔 **¿Qué desea hacer ahora?**", reply_markup=markup, parse_mode="Markdown")

    def mostrar_opciones_fecha(self, chat_id, message_id):
        markup = InlineKeyboardMarkup(row_width=2)
        markup.add(
            InlineKeyboardButton("📅 Hoy", callback_data="set_fecha_hoy"),
            InlineKeyboardButton("🗓️ Calendario", callback_data="set_fecha_cal"),
            InlineKeyboardButton("🔙 Volver", callback_data="ir_inicio")
        )
        try:
            self.bot.edit_message_text("📆 **¿Qué fecha desea consultar?**", chat_id, message_id, reply_markup=markup, parse_mode="Markdown")
        except ApiTelegramException: pass

    def mostrar_sub_marcacion(self, chat_id, message_id):
        fecha_act = self.sessions[chat_id].get('fecha_ver', datetime.now().date())
        markup = InlineKeyboardMarkup(row_width=2)
        markup.add(
            InlineKeyboardButton("🟢 Entrada", callback_data="ver_entrada"),
            InlineKeyboardButton("🔴 Salida", callback_data="ver_salida"),
            InlineKeyboardButton("🔙 Cambiar Fecha", callback_data="menu_sel_fecha")
        )
        try:
            self.bot.edit_message_text(f"📋 **Asistencia del: {fecha_act}**", chat_id, message_id, reply_markup=markup, parse_mode="Markdown")
        except ApiTelegramException: pass

    def mostrar_sub_reportes(self, chat_id, message_id):
        markup = InlineKeyboardMarkup(row_width=2)
        markup.add(
            InlineKeyboardButton("📅 Mes Actual", callback_data="rep_mes"),
            InlineKeyboardButton("🗓️ Semana Actual", callback_data="rep_semana"),
            InlineKeyboardButton("🔙 Volver", callback_data="ir_inicio")
        )
        try:
            self.bot.edit_message_text("📊 **Seleccione Período**", chat_id, message_id, reply_markup=markup, parse_mode="Markdown")
        except ApiTelegramException: pass

    # ---------------------------------------------------------
    # CALLBACKS
    # ---------------------------------------------------------
    def manejar_callbacks(self, call):
        """
        Maneja todos los callbacks de botones inline.

        Args:
            call: Objeto CallbackQuery de Telegram
        """
        cid = call.message.chat.id
        mid = call.message.message_id
        data = call.data

        try:
            self.bot.answer_callback_query(call.id)
        except Exception:
            pass

        if data == "ignore": return

        if data == "accion_salir":
            self.cerrar_sesion(cid, motivo="manual", message_id=mid)
            return

        # CAMBIAR SEDE (sin cerrar sesión)
        if data == "accion_cambiar_sede":
            if cid not in self.sessions or not self.sessions[cid].get('auth'):
                return

            try:
                self.bot.delete_message(cid, mid)
            except:
                pass

            logger.info(f"Usuario {self.sessions[cid].get('user_info')} solicitó cambiar de sede")
            self.mostrar_menu_sedes(cid)
            return

        # SELECCIÓN DE SEDE (antes de validar sesión completa)
        if data.startswith("sede_"):
            if cid not in self.sessions or not self.sessions[cid].get('auth'):
                return

            sede_seleccionada = data.replace("sede_", "").replace("_", " ")
            if sede_seleccionada not in SEDES_DISPONIBLES:
                logger.warning(f"Callback con sede inválida ignorado: '{sede_seleccionada}'")
                return
            self.sessions[cid]['sede'] = sede_seleccionada
            self.sessions[cid]['last_active'] = datetime.now()

            logger.info(f"Usuario {self.sessions[cid]['user_info']} seleccionó sede: {sede_seleccionada}")

            try:
                self.bot.delete_message(cid, mid)
            except:
                pass

            self.bot.send_message(
                cid,
                f"✅ **Sede seleccionada:** {sede_seleccionada}",
                parse_mode="Markdown"
            )
            self.mostrar_menu_principal(cid)
            return

        if not self._sesion_valida(cid, message_id_to_delete=mid):
            return

        # Verificar que la sede esté seleccionada
        if not self.sessions[cid].get('sede'):
            self.bot.send_message(cid, "⚠️ Debe seleccionar una sede primero.")
            self.mostrar_menu_sedes(cid)
            return

        # NAVEGACIÓN
        if data == "ir_inicio":
            try: self.bot.delete_message(cid, mid)
            except: pass
            self.mostrar_menu_principal(cid)

        elif data == "ir_inicio_limpio":
            try: self.bot.delete_message(cid, mid)
            except: pass
            self.mostrar_menu_principal(cid)
        
        elif data == "menu_reportes":
            self.mostrar_sub_reportes(cid, mid)

        elif data == "menu_sel_fecha":
            self.mostrar_opciones_fecha(cid, mid)

        elif data == "set_fecha_hoy":
            self.sessions[cid]['fecha_ver'] = datetime.now().date()
            self.mostrar_sub_marcacion(cid, mid)

        elif data == "set_fecha_cal":
            markup = CalendarHelper.create_calendar()
            self.bot.edit_message_text("🗓️ **Seleccione un día:**", cid, mid, reply_markup=markup, parse_mode="Markdown")

        # CALENDARIO
        elif data.startswith("NAV_"):
            _, year, month = data.split('_')
            markup = CalendarHelper.create_calendar(int(year), int(month))
            self.bot.edit_message_text("🗓️ **Seleccione un día:**", cid, mid, reply_markup=markup, parse_mode="Markdown")

        elif data.startswith("CAL_"):
            _, year, month, day = data.split('_')
            self.sessions[cid]['fecha_ver'] = date(int(year), int(month), int(day))
            self.mostrar_sub_marcacion(cid, mid)

        # GENERACIÓN DE DATOS (AQUÍ PONES EL 'TYPING')
        elif data in ["ver_entrada", "ver_salida"]:
            # --- UX: MOSTRAR QUE ESTÁ PENSANDO ---
            self.bot.send_chat_action(cid, 'typing') 
            
            try: self.bot.delete_message(cid, mid)
            except: pass
            self._mostrar_marcaciones(cid, data)
        
        elif data in ["rep_mes", "rep_semana"]:
            self.sessions[cid]['periodo'] = "mes" if data == "rep_mes" else "semana"
            self._mostrar_filtro_reporte(cid, mid)
        
        elif data == "filtro_todos":
            self.bot.send_chat_action(cid, 'typing') # UX
            try: self.bot.delete_message(cid, mid)
            except: pass
            self._generar_reporte_todos(cid)
            
        elif data == "filtro_empleado":
            self._mostrar_lista_empleados(cid, mid)
            
        elif data.startswith("calc_"):
            self.bot.send_chat_action(cid, 'typing') # UX
            try: self.bot.delete_message(cid, mid)
            except: pass
            self._generar_reporte_individual(cid, data.split("_")[1])

    # ---------------------------------------------------------
    # REPORTES
    # ---------------------------------------------------------
    def _mostrar_marcaciones(self, cid, tipo_data):
        """
        Muestra las marcaciones de entrada o salida para una fecha.

        Args:
            cid: Chat ID
            tipo_data: 'ver_entrada' o 'ver_salida'
        """
        fecha_consulta = self.sessions[cid].get('fecha_ver', datetime.now().date())
        sede = self.sessions[cid].get('sede', 'San Eugenio')
        df = self.data_manager.obtener_datos_fecha(fecha_consulta, sede)
        tipo_lbl = "Entrada" if tipo_data == "ver_entrada" else "Salida"

        logger.info(f"Mostrando {tipo_lbl} para sede '{sede}', fecha {fecha_consulta}. Total registros: {len(df)}")

        if df.empty:
            self.bot.send_message(
                cid,
                f"⚠️ No hay empleados registrados en la sede **{sede}** para el **{fecha_consulta}**.",
                parse_mode="Markdown"
            )
        else:
            lines = []
            registros_procesados = 0
            registros_filtrados = 0

            for idx, row in df.iterrows():
                # Filtrar vacaciones (V) y descansos (DS) - estos no se muestran
                if str(row['ingreso']).strip().upper() in ['V', 'DS']:
                    registros_filtrados += 1
                    logger.debug(f"Filtrado registro {idx}: {row['nombre']} - Tipo: {row['ingreso']}")
                    continue

                val = row['ingreso'] if tipo_data == "ver_entrada" else row['salida']

                if val == "xmarcar":
                    info = "🚫 Sin marcar"
                elif val == "falta":
                    info = "❌ FALTA"
                else:
                    info = f"🕒 {val}"

                lines.append(f"👤 {row['nombre']} | {info}")
                registros_procesados += 1

            logger.info(f"Registros procesados: {registros_procesados}, Registros filtrados (V/DS): {registros_filtrados}")

            if not lines:
                self.bot.send_message(
                    cid,
                    f"ℹ️ No hay empleados activos para mostrar en **{sede}** el **{fecha_consulta}**.\n\n"
                    f"(Todos están de vacaciones o descanso)",
                    parse_mode="Markdown"
                )
            else:
                cuerpo = "\n".join(lines)
                mensaje = f"📋 **{tipo_lbl} - {sede}**\n📅 {fecha_consulta}\n\n{cuerpo}"

                # Telegram tiene límite de 4096 caracteres por mensaje
                if len(mensaje) > 4000:
                    # Dividir en múltiples mensajes
                    self.bot.send_message(cid, f"📋 **{tipo_lbl} - {sede}**\n📅 {fecha_consulta}\n", parse_mode="Markdown")
                    chunk_size = 50
                    for i in range(0, len(lines), chunk_size):
                        chunk = "\n".join(lines[i:i+chunk_size])
                        self.bot.send_message(cid, chunk, parse_mode="Markdown")
                else:
                    self.bot.send_message(cid, mensaje, parse_mode="Markdown")

        self.mostrar_menu_continuar(cid)

    def _mostrar_filtro_reporte(self, cid, mid):
        periodo = self.sessions[cid].get('periodo', 'mes')
        markup = InlineKeyboardMarkup()
        markup.add(InlineKeyboardButton("👤 Por Empleado", callback_data="filtro_empleado"))
        markup.add(InlineKeyboardButton("👥 Todos", callback_data="filtro_todos"))
        markup.add(InlineKeyboardButton("🔙 Volver", callback_data="menu_reportes"))
        try:
            self.bot.edit_message_text(f"Reporte: {periodo.upper()}", cid, mid, reply_markup=markup)
        except ApiTelegramException: pass

    def _mostrar_lista_empleados(self, cid, mid):
        """
        Muestra la lista de empleados para seleccionar.

        Args:
            cid: Chat ID
            mid: Message ID
        """
        sede = self.sessions[cid].get('sede', 'San Eugenio')
        lista = self.data_manager.obtener_lista_empleados(sede)
        markup = InlineKeyboardMarkup(row_width=2)
        botones = [InlineKeyboardButton(emp, callback_data=f"calc_{emp}") for emp in lista]
        markup.add(*botones)
        markup.add(InlineKeyboardButton("🔙 Cancelar", callback_data="menu_reportes"))
        try:
            self.bot.edit_message_text("Seleccione empleado:", cid, mid, reply_markup=markup)
        except ApiTelegramException: pass

    def _generar_reporte_todos(self, cid):
        """
        Genera reporte de todos los empleados.

        Args:
            cid: Chat ID
        """
        periodo = self.sessions[cid].get('periodo', 'mes')
        sede = self.sessions[cid].get('sede', 'San Eugenio')
        hoy_dt = datetime.now()
        fecha_ref = datetime(hoy_dt.year, hoy_dt.month, hoy_dt.day)

        df = self.data_manager.obtener_datos_periodo(periodo, fecha_ref, sede)
        stats = self.stats.calcular_faltas_y_salidas(df)
        
        if stats.empty:
            self.bot.send_message(cid, "No hay datos.")
        else:
            msj = f"📊 **Reporte {periodo.upper()}**\n\n"
            for _, row in stats.iterrows():
                msj += f"`{row['Nombre'][:12]} | F:{row['Faltas']} | SS:{row['Sin Salida']}`\n"
            self.bot.send_message(cid, msj, parse_mode="Markdown")
        
        self.mostrar_menu_continuar(cid)

    def _generar_reporte_individual(self, cid, nombre):
        """
        Genera reporte individual para un empleado específico.

        Args:
            cid: Chat ID
            nombre: Nombre del empleado
        """
        periodo = self.sessions[cid].get('periodo', 'mes')
        sede = self.sessions[cid].get('sede', 'San Eugenio')
        hoy_dt = datetime.now()
        fecha_ref = datetime(hoy_dt.year, hoy_dt.month, hoy_dt.day)

        df = self.data_manager.obtener_datos_periodo(periodo, fecha_ref, sede)
        stats = self.stats.calcular_faltas_y_salidas(df, empleado=nombre)
        
        if not stats.empty:
            row = stats.iloc[0]
            msj = f"👤 **{row['Nombre']}**\nFaltas: {row['Faltas']}\nSin Salida: {row['Sin Salida']}"
            self.bot.send_message(cid, msj, parse_mode="Markdown")
        else:
             self.bot.send_message(cid, f"No hay datos para {nombre} en este periodo.")

        self.mostrar_menu_continuar(cid)

    def run(self):
        logger.info("🤖 Bot Iniciado y Escuchando...")
        self.bot.infinity_polling(timeout=10, long_polling_timeout=5, restart_on_change=False)