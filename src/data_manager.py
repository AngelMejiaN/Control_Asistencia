import pandas as pd
import logging
from datetime import datetime, timedelta
from sqlalchemy import create_engine, text
from .config import Config

# Configurar logger para este archivo
logger = logging.getLogger("DataManager")

class DataManager:
    def __init__(self):
        self.engine = None
        try:
            self.engine = create_engine(
                Config.SQL_CONN_STRING,
                pool_pre_ping=True,
                pool_recycle=3600
            )
            logger.info("✅ Conexión a SQL Server lista.")
        except Exception as e:
            logger.error(f"❌ Error configurando SQL: {e}")

    @staticmethod
    def _formatear_nombre_corto(nombre_completo):
        """Transforma 'APELLIDOP APELLIDOM, NOMBRES' -> 'Nombre ApellidoP'"""
        if not isinstance(nombre_completo, str) or ',' not in nombre_completo:
            return str(nombre_completo).title()
        try:
            partes = nombre_completo.split(',')
            apellido_p = partes[0].strip().split()[0] if partes[0].strip() else ""
            nombre_p = partes[1].strip().split()[0] if partes[1].strip() else ""
            return f"{nombre_p} {apellido_p}".title()
        except:
            return nombre_completo

    def validar_credenciales(self, usuario, clave):
        """Valida usuario usando PARÁMETROS SEGUROS (Evita inyección SQL)"""
        if not self.engine: return False, "Error de conexión a BD"

        try:
            # --- SEGURIDAD (OPCIÓN 1): CONSULTA PARAMETRIZADA ---
            # Usamos :u y :c como marcadores de posición
            query = text(f"EXEC {Config.SQL_SP_LOGIN} @Usuario=:u, @Clave=:c")
            params = {"u": usuario, "c": clave}
            
            with self.engine.connect() as conn:
                df = pd.read_sql(query, conn, params=params)

            if df.empty: 
                logger.warning(f"Intento de login fallido: Usuario '{usuario}' no encontrado.")
                return False, "Usuario no encontrado."
            
            row = df.iloc[0]
            if str(row['Resultado']).upper() == 'OK':
                nom_corto = row['NomCorto'] if 'NomCorto' in row else usuario
                logger.info(f"Login exitoso: {nom_corto}")
                return True, nom_corto
            else:
                logger.warning(f"Login fallido para '{usuario}': Credenciales inválidas.")
                return False, "Credenciales inválidas."
        except Exception as e:
            logger.error(f"❌ Error Login SQL: {e}")
            return False, "Error interno."

    def _ejecutar_consulta(self, fecha_inicio, fecha_fin, sede="San Eugenio"):
        """
        Ejecuta consultas a la base de datos para obtener registros de asistencia.

        Args:
            fecha_inicio: Fecha de inicio del periodo a consultar
            fecha_fin: Fecha de fin del periodo a consultar
            sede: Nombre de la sede a consultar (default: "San Eugenio")

        Returns:
            DataFrame con los datos de asistencia procesados
        """
        df_final = pd.DataFrame()
        if not self.engine: return df_final

        # Logging para debug
        logger.info(f"Consultando asistencia para sede: '{sede}' | Periodo: {fecha_inicio} a {fecha_fin}")

        try:
            # Formatos de fecha
            f_ini_str = fecha_inicio.strftime('%d-%m-%Y')
            f_fin_str = fecha_fin.strftime('%d-%m-%Y')
            f_iso = fecha_inicio.strftime('%Y-%m-%d')

            with self.engine.connect() as conn:

                # 1. ASISTENCIA
                # Usamos parámetros seguros también aquí
                query_asist = text(f"EXEC {Config.SQL_SP_ASISTENCIA} @Sede=:sede, @Desde=:ini, @Hasta=:fin, @Documento=NULL")
                params_asist = {"sede": sede, "ini": f_ini_str, "fin": f_fin_str}

                logger.debug(f"Ejecutando SP asistencia con parámetros: {params_asist}")
                df_asist = pd.read_sql(query_asist, conn, params=params_asist)
                logger.debug(f"Registros obtenidos del SP asistencia: {len(df_asist)}")

                if not df_asist.empty:
                    mapeo = {'Nombres': 'nombre', 'HEntrada': 'ingreso', 'HSalida': 'salida', 'FEntrada': 'fecha'}
                    df_asist.rename(columns=mapeo, inplace=True)

                # 2. FALTANTES
                df_missing = pd.DataFrame()
                if fecha_inicio == fecha_fin:
                    query_miss = text(f"EXEC {Config.SQL_SP_FALTANTES} @sede=:sede, @Fecha=:fecha")
                    params_miss = {"sede": sede, "fecha": f_iso}

                    try:
                        df_missing = pd.read_sql(query_miss, conn, params=params_miss)
                    except Exception as e:
                        logger.warning(f"SP Faltantes vacío o error: {e}")

                    if not df_missing.empty:
                        col_nombre = 'Nombres' if 'Nombres' in df_missing.columns else df_missing.columns[0]
                        df_missing.rename(columns={col_nombre: 'nombre'}, inplace=True)
                        df_missing['ingreso'] = 'xmarcar'
                        df_missing['salida'] = 'xmarcar'
                        df_missing['fecha'] = f_ini_str

                        # IMPORTANTE: Agregar columna de sede para que el filtrado posterior funcione
                        # Detectar si df_asist tiene columna de sede
                        columnas_sede_posibles = ['Sede', 'sede', 'SEDE', 'NombreSede', 'nombre_sede']
                        for col_sede in columnas_sede_posibles:
                            if col_sede in df_asist.columns:
                                df_missing[col_sede] = sede  # Asignar la sede solicitada
                                logger.debug(f"Agregada columna '{col_sede}' a df_missing con valor '{sede}'")
                                break

                        cols = [c for c in ['nombre', 'ingreso', 'salida', 'fecha'] if c in df_missing.columns]
                        df_missing = df_missing[cols + [c for c in df_missing.columns if c in columnas_sede_posibles]]

                # 3. UNIÓN
                df_final = pd.concat([df_asist, df_missing], ignore_index=True)
                logger.debug(f"Total registros después de concat: {len(df_final)}")
                logger.debug(f"Registros con 'xmarcar': {len(df_final[df_final['ingreso'] == 'xmarcar']) if 'ingreso' in df_final.columns else 0}")

        except Exception as e:
            logger.error(f"❌ ERROR SQL GENERAL: {e}")
            return pd.DataFrame()

        # --- LIMPIEZA Y FILTRADO ---
        if not df_final.empty:
            # FILTRADO ADICIONAL DE SEGURIDAD POR SEDE
            # Si el DataFrame tiene una columna relacionada con sede, filtrar por ella
            columnas_sede_posibles = ['Sede', 'sede', 'SEDE', 'NombreSede', 'nombre_sede']
            columna_sede_encontrada = None

            for col in columnas_sede_posibles:
                if col in df_final.columns:
                    columna_sede_encontrada = col
                    break

            if columna_sede_encontrada:
                # Filtrar solo los registros de la sede solicitada
                registros_antes = len(df_final)

                # Filtrar manejando NaN: mantener solo los que coinciden con la sede o son NaN
                # Los NaN se mantienen porque pueden ser registros importantes (ej: faltantes)
                mask_sede = (
                    df_final[columna_sede_encontrada].notna() &
                    (df_final[columna_sede_encontrada].str.strip().str.upper() == sede.strip().upper())
                )
                # También incluir registros sin sede (NaN) si tienen 'xmarcar' o 'falta'
                mask_sin_sede = df_final[columna_sede_encontrada].isna()

                df_final = df_final[mask_sede | mask_sin_sede]
                registros_despues = len(df_final)

                if registros_antes != registros_despues:
                    logger.warning(
                        f"⚠️ FILTRADO ADICIONAL APLICADO: Se eliminaron {registros_antes - registros_despues} "
                        f"registros que no pertenecían a la sede '{sede}'. "
                        f"Esto sugiere que el SP no está filtrando correctamente."
                    )
                logger.info(f"Registros finales para sede '{sede}': {registros_despues}")
            else:
                logger.debug(f"No se encontró columna de sede en el DataFrame. Columnas disponibles: {list(df_final.columns)}")
                logger.debug("Confiando en el filtrado del Stored Procedure.")

        if not df_final.empty:
            if 'nombre' in df_final.columns:
                df_final['nombre'] = df_final['nombre'].apply(self._formatear_nombre_corto)

            if 'fecha' in df_final.columns:
                df_final['fecha_dt'] = pd.to_datetime(df_final['fecha'], errors='coerce')

            for col in ['ingreso', 'salida']:
                if col in df_final.columns:
                    df_final[col] = df_final[col].astype(str)
                    df_final[col] = df_final[col].replace(['00:00:00', 'None', 'nan', 'NULL'], 'xmarcar')
                    df_final[col] = df_final[col].apply(lambda x: x.split(' ')[-1] if ' ' in x else x)
                    df_final[col] = df_final[col].apply(lambda x: x.split('.')[0] if '.' in x else x)

            if 'ingreso' in df_final.columns:
                df_final.sort_values(by='ingreso', inplace=True)

        return df_final

    # --- MÉTODOS PÚBLICOS ---
    def obtener_datos_fecha(self, fecha_obj, sede="San Eugenio"):
        """
        Obtiene datos de asistencia para una fecha específica.

        Args:
            fecha_obj: Fecha a consultar
            sede: Sede a consultar (default: "San Eugenio")

        Returns:
            DataFrame con los datos de asistencia
        """
        return self._ejecutar_consulta(fecha_obj, fecha_obj, sede)

    def obtener_datos_periodo(self, tipo_periodo, fecha_referencia, sede="San Eugenio"):
        """
        Obtiene datos de asistencia para un periodo (mes o semana).

        Args:
            tipo_periodo: 'mes' o 'semana'
            fecha_referencia: Fecha de referencia para calcular el periodo
            sede: Sede a consultar (default: "San Eugenio")

        Returns:
            DataFrame con los datos de asistencia del periodo
        """
        fecha_fin = fecha_referencia
        if tipo_periodo == 'mes':
            fecha_inicio = fecha_referencia.replace(day=1)
        elif tipo_periodo == 'semana':
            fecha_inicio = fecha_referencia - timedelta(days=fecha_referencia.weekday())
        else:
            return pd.DataFrame()
        return self._ejecutar_consulta(fecha_inicio.date(), fecha_fin.date(), sede)

    def obtener_datos_periodo_rango(self, fecha_inicio, fecha_fin, sede="San Eugenio"):
        """Obtiene datos de asistencia para un rango de fechas arbitrario.

        Args:
            fecha_inicio: date de inicio
            fecha_fin: date de fin
            sede: sede a consultar
        Returns:
            DataFrame de marcaciones del periodo.
        """
        return self._ejecutar_consulta(fecha_inicio, fecha_fin, sede)

    def obtener_lista_empleados(self, sede="San Eugenio"):
        """
        Obtiene lista de empleados únicos para una sede.

        Args:
            sede: Sede a consultar (default: "San Eugenio")

        Returns:
            Lista ordenada de nombres de empleados
        """
        fecha_hoy = datetime.now().date()
        df = self._ejecutar_consulta(fecha_hoy, fecha_hoy, sede)
        if df.empty: return []
        return sorted(df['nombre'].unique())