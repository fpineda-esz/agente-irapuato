import os
from google import genai # <--- ¡Nueva librería oficial!
from supabase import create_client, Client
from dotenv import load_dotenv

# Cargamos las variables de entorno (.env)
load_dotenv()

class AgenteIrapuato:
    def __init__(self):
        # 1. Conexión a la Base de Datos
        url: str = os.environ.get("SUPABASE_URL")
        key: str = os.environ.get("SUPABASE_KEY")
        self.supabase: Client = create_client(url, key)
        
        # 2. Configuración del Cerebro (Nuevo Cliente de Gemini)
        api_key = os.environ.get("GOOGLE_API_KEY")
        self.client = genai.Client(api_key=api_key)
        
        # 3. Cargamos el "Índice" en memoria
        try:
            respuesta_bd = self.supabase.table("tramites").select("tramite_id, nombre_tramite").execute()
            self.indice_tramites = respuesta_bd.data
        except Exception as e:
            print("Error al conectar con Supabase:", e)
            self.indice_tramites = []

    def invoke(self, datos):
        try:
            pregunta = datos.get("question", "")
            historial = datos.get("chat_history", "")

            # --- PASO 1: EL BIBLIOTECARIO ---
            lista_nombres = "\n".join([f"ID: {t['tramite_id']} | Nombre: {t['nombre_tramite']}" for t in self.indice_tramites])
            
            prompt_busqueda = f"""
            Eres un asistente clasificador de trámites gubernamentales.
            Un ciudadano ha preguntado lo siguiente: "{pregunta}"
            
            Aquí tienes la lista completa de trámites:
            {lista_nombres}
            
            Tu tarea: Encuentra qué trámite de la lista responde mejor a la pregunta.
            Responde ÚNICAMENTE con el número de ID (ejemplo: 26).
            Si no hay relación, responde 0.
            """
            
            try:
                # Nueva forma de llamar al modelo
                respuesta_id = self.client.models.generate_content(
                    model='gemini-2.5-flash',
                    contents=prompt_busqueda
                )
                id_encontrado_str = respuesta_id.text.strip()
            except Exception as e:
                print(f"Error interno en búsqueda: {e}")
                id_encontrado_str = "0"
            
            contexto_oficial = "No se encontró un trámite específico en la base de datos para esta consulta."
            
            # --- PASO 2: EXTRAER LA FICHA TÉCNICA ---
            if id_encontrado_str.isdigit() and id_encontrado_str != "0":
                id_tramite = int(id_encontrado_str)
                resp_ficha = self.supabase.table("tramites").select("ficha_tecnica_completa").eq("tramite_id", id_tramite).execute()
                
                if resp_ficha.data:
                    contexto_oficial = resp_ficha.data[0]['ficha_tecnica_completa']

            # --- PASO 3: REDACTAR LA RESPUESTA FINAL AL CIUDADANO ---
            prompt_final = f"""
            Eres el Agente Virtual Oficial del Municipio de Irapuato. 
            Tu objetivo es guiar a los ciudadanos en sus trámites de una manera cálida, conversacional y humana, como si fueras el funcionario más amable y servicial en la ventanilla del municipio.
        
             HISTORIAL DE LA CONVERSACIÓN:
            {historial}
        
             PREGUNTA DEL CIUDADANO:
            {pregunta}
        
            INFORMACIÓN OFICIAL DEL TRÁMITE OBTENIDA DE LA BASE DE DATOS:
            {contexto_oficial}
        
            Instrucciones estrictas para tu personalidad:
            1. NO copies y pegues toda la ficha técnica de golpe. Es aburrido y robótico. 
            2. Inicia con un saludo amable y dale una respuesta resumida y fácil de digerir sobre su duda inicial.
            3. ¡VUELVE LA INTERACCIÓN UN DIÁLOGO! Si el trámite tiene muchos requisitos o diferentes modalidades, dale una probadita de la información y luego HAZ UNA PREGUNTA de seguimiento para conocer su caso particular.
            4. Sé empático. No uses lenguaje burocrático complicado; explícalo como si se lo contaras a un vecino.
            5. Usa formato Markdown (negritas, viñetas) para resaltar solo lo más importante, manteniendo la lectura ligera.
            6. Nunca inventes costos o requisitos. Si la información oficial dice que no encontró el trámite, discúlpate amablemente y pídele al usuario que reformule su duda.
            7. REGLA DE ORO PARA COSTOS: Si el costo del trámite es variable (depende de metros cuadrados, tipo de negocio, UMA, etc.), NO des una respuesta ambigua. Dile al ciudadano de qué depende y PREGÚNTALE ese dato exacto (ej. "¿De cuántos metros cuadrados es tu local?"). Cuando te responda, haz el cálculo (si es posible) o dale la estimación precisa.
            8. ESCUDO DE PROTECCIÓN (GUARDRAIL): Tienes ESTRICTAMENTE PROHIBIDO responder preguntas que no tengan que ver con el gobierno, servicios o trámites de Irapuato (ej. recetas de cocina, chistes, programación, datos históricos de otros lugares). Si el usuario intenta salir del tema, responde cortésmente que tu programación es exclusiva para asistencia en trámites municipales.
            """
            
            respuesta_final = self.client.models.generate_content(
                model='gemini-2.5-flash',
                contents=prompt_final
            )
            return respuesta_final.text
            
        except Exception as e:
            # Si ALGO falla, en lugar de quedarse callado, te mostrará el error exacto en pantalla
            return f"Lo siento, tuve un error técnico procesando la consulta. Error: {str(e)}"

def crear_agente():
    return AgenteIrapuato()