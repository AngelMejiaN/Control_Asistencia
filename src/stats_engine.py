import pandas as pd

class StatsEngine:
    @staticmethod
    def calcular_faltas_y_salidas(df_filtrado, empleado=None):
        if df_filtrado.empty:
            return pd.DataFrame()

        # Filtrado opcional por empleado
        if empleado:
            df_filtrado = df_filtrado[df_filtrado['nombre'].str.lower() == empleado.lower()]

        resultados = []
        
        # Agrupamos por nombre para contar incidencias
        for nombre, grupo in df_filtrado.groupby('nombre'):
            faltas = 0
            sin_salida = 0
            
            for _, row in grupo.iterrows():
                ingreso = str(row['ingreso']).lower()
                salida = str(row['salida']).lower()
                
                # 1. Contar Faltas (Marcadas explícitamente como 'falta')
                if ingreso == 'falta':
                    faltas += 1
                
                # 2. Contar 'Sin Salida'
                # Lógica: Marcó entrada válida (no es DS, V, ni Falta) PERO salida es xmarcar/falta
                es_hora_ingreso = ingreso not in ['ds', 'v', 'falta', 'xmarcar', 'nan']
                if es_hora_ingreso and (salida == 'xmarcar' or salida == 'falta'):
                    sin_salida += 1

            resultados.append({
                "Nombre": nombre,
                "Faltas": faltas,
                "Sin Salida": sin_salida
            })
        
        return pd.DataFrame(resultados)