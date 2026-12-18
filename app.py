import collections
import collections.abc
import os

# Compatibilidad para librerías heredadas (como frozendict==1.2 / experta)
# en versiones recientes de Python (3.10+ / 3.14) donde collections.Mapping
# fue movido a collections.abc.
for _attr in (
    "Mapping",
    "MutableMapping",
    "Sequence",
    "Set",
    "MutableSet",
    "Iterable",
    "Callable",
):
    if not hasattr(collections, _attr) and hasattr(collections.abc, _attr):
        setattr(collections, _attr, getattr(collections.abc, _attr))

from experta import DefFacts, Fact, KnowledgeEngine, NOT, Rule, W
from flask import Flask, render_template, request

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret-change-me")

CULTIVOS_DISPONIBLES = [
    ("hortaliza_rastrera", "Hortalizas y rastreras (ayote, calabaza, huerta)"),
    ("frutal_trepador", "Frutales y trepadoras (pitahaya, enredaderas)"),
    ("ornamental_rosal", "Ornamentales y arbustos (rosales, jardín)"),
    ("general_maceta", "Cultivo general en maceta o sustrato"),
]

CLIMAS_DISPONIBLES = [
    ("calido_seco", "Clima cálido o seco / sol intenso"),
    ("humedo_lluvioso", "Clima húmedo, lluvioso o con neblina"),
    ("templado", "Clima templado o variable"),
]

SENALES_DISPONIBLES = [
    ("hojas_amarillas", "Hojas amarillas"),
    ("tierra_encharcada", "Tierra encharcada o muy húmeda"),
    ("manchas_o_mordeduras", "Manchas, agujeros, hongos o bichos en hojas/tallos"),
    ("exceso_sol", "Exposición directa y prolongada al sol fuerte"),
    ("poca_luz", "Poca luz o sombra constante"),
    ("hojas_marchitas_secas", "Hojas marchitas, caídas o bordes secos"),
    ("suelo_seco_compactado", "Sustrato seco, duro o agrietado"),
    ("crecimiento_debil", "Crecimiento lento, brotes débiles o poca floración/fruto"),
]


class AsistenteHuerto(KnowledgeEngine):
    def __init__(self):
        super().__init__()
        self.diagnostico = (
            "No se pudo determinar un diagnóstico específico con la combinación actual."
        )
        self.motivo = (
            "Las señales marcadas no coinciden de forma exacta con una regla prioritaria "
            "para el cultivo y clima indicados."
        )
        self.recomendacion = (
            "Revisa el drenaje, la humedad del sustrato y el estado del follaje o tallos, "
            "y verifica si hay más señales visibles en la planta."
        )
        self.abonos_insumos = (
            "Compost maduro o humus de lombriz en dosis moderada una vez estabilizada la humedad."
        )
        self.nivel_atencion = "Revisión preventiva"
        self.tipo_estado = "preventivo"

    @DefFacts()
    def _initial_action(self):
        yield Fact(action="evaluar_huerto")

    @Rule(
        Fact(action="evaluar_huerto"),
        NOT(Fact(senal=W())),
        salience=20,
    )
    def sin_senales(self):
        self.diagnostico = "No se seleccionaron señales observables."
        self.motivo = "El motor requiere al menos una señal visible para iniciar la inferencia."
        self.recomendacion = (
            "Vuelve al asistente, elige el tipo de cultivo, el clima y marca las señales "
            "que observes en tu planta."
        )
        self.abonos_insumos = "Sin aplicación recomendada hasta registrar señales."
        self.nivel_atencion = "Pendiente de datos"
        self.tipo_estado = "preventivo"

    @Rule(
        Fact(senal="hojas_amarillas"),
        Fact(senal="tierra_encharcada"),
        salience=15,
    )
    def exceso_riego(self):
        self.diagnostico = "Posible exceso de riego y falta de oxigenación radicular."
        self.motivo = (
            "Se combinan hojas amarillas con tierra encharcada o exceso de humedad en la zona de raíces."
        )
        self.recomendacion = (
            "Suspende el riego temporalmente, revisa que los orificios de drenaje no estén obstruidos "
            "y permite que el sustrato se airee antes de volver a regar."
        )
        self.abonos_insumos = (
            "No aplicar fertilizantes líquidos encharcados; incorporar arena gruesa o perlita "
            "en futuros cambios de sustrato y aplicar enraizante o compost suave al recuperar."
        )
        self.nivel_atencion = "Atención inmediata"
        self.tipo_estado = "alerta"

    @Rule(
        Fact(clima="humedo_lluvioso"),
        Fact(senal="manchas_o_mordeduras"),
        salience=14,
    )
    def humedad_hongos_plagas(self):
        self.diagnostico = "Posible proliferación fúngica o plaga favorecida por alta humedad."
        self.motivo = (
            "El entorno húmedo o lluvioso junto con manchas o daños en hojas/tallos favorece "
            "hongos foliares e insectos."
        )
        self.recomendacion = (
            "Poda con herramienta limpia las hojas muy dañadas, mejora la ventilación entre plantas "
            "y evita mojar el follaje al final de la tarde."
        )
        self.abonos_insumos = (
            "Aplicar control preventivo suave (como extracto de neem o preparados botánicos/biológicos "
            "según el cultivo) y reforzar con potasio y calcio equilibrados."
        )
        self.nivel_atencion = "Atención inmediata"
        self.tipo_estado = "alerta"

    @Rule(
        Fact(senal="exceso_sol"),
        Fact(senal="hojas_marchitas_secas"),
        salience=13,
    )
    def estres_termico(self):
        self.diagnostico = "Posible estrés térmico o quemadura por radiación solar."
        self.motivo = (
            "La exposición prolongada al sol fuerte junto con hojas marchitas o bordes secos "
            "indica deshidratación por calor."
        )
        self.recomendacion = (
            "Brinda media sombra en las horas de mayor radiación, riega preferiblemente al amanecer "
            "o al caer la tarde y evita mojar hojas calientes bajo sol directo."
        )
        self.abonos_insumos = (
            "Acolchado orgánico (mulch de paja, hojarasca seca o corteza) para moderar la temperatura "
            "del suelo y aminoácidos o compost suave una vez fresca la planta."
        )
        self.nivel_atencion = "Atención inmediata"
        self.tipo_estado = "alerta"

    @Rule(
        Fact(cultivo="hortaliza_rastrera"),
        Fact(senal="crecimiento_debil"),
        NOT(Fact(senal="tierra_encharcada")),
        salience=12,
    )
    def nutricion_hortaliza(self):
        self.diagnostico = "Posible deficiencia nutricional en etapa vegetativa o de desarrollo."
        self.motivo = (
            "En cultivos de hortaliza o rastreras con crecimiento lento sin encharcamiento, "
            "suele faltar disponibilidad de nutrientes o materia orgánica."
        )
        self.recomendacion = (
            "Mantén humedad pareja sin encharcar, deshierba la competencia cercana y revisa "
            "que el suelo tenga estructura suelta."
        )
        self.abonos_insumos = (
            "Compost bien descompuesto, humus de lombriz o fórmulas balanceadas/NPK según etapa "
            "(por ejemplo, mayor aporte nitrogenado en crecimiento y fósforo/potasio en floración/fruto)."
        )
        self.nivel_atencion = "Atención moderada"
        self.tipo_estado = "moderado"

    @Rule(
        Fact(cultivo="frutal_trepador"),
        Fact(senal="crecimiento_debil"),
        NOT(Fact(senal="tierra_encharcada")),
        salience=12,
    )
    def nutricion_trepadora(self):
        self.diagnostico = "Posible carencia nutricional o soporte insuficiente en planta trepadora."
        self.motivo = (
            "Las plantas trepadoras o frutales requieren buen anclaje y nutrientes sostenidos "
            "para sostener tallos y brotes."
        )
        self.recomendacion = (
            "Asegura que los tallos o guías estén bien sujetados a su tutor o soporte y mantén "
            "el suelo aireado alrededor de la base."
        )
        self.abonos_insumos = (
            "Abono orgánico maduro (compost o estiércol curado) y fertilización fraccionada "
            "adecuada a la etapa de crecimiento o producción."
        )
        self.nivel_atencion = "Atención moderada"
        self.tipo_estado = "moderado"

    @Rule(
        Fact(senal="manchas_o_mordeduras"),
        NOT(Fact(senal="tierra_encharcada")),
        salience=10,
    )
    def posible_plaga(self):
        self.diagnostico = "Posible presencia de plaga o daño foliar."
        self.motivo = (
            "Se observan manchas, mordeduras o insectos en hojas/tallos sin saturación de agua en el suelo."
        )
        self.recomendacion = (
            "Revisa el envés de las hojas, retira partes severamente afectadas y mantén vigilancia "
            "cada pocos días para evitar que avance."
        )
        self.abonos_insumos = (
            "Aceite de neem o jabón potásico en dosis recomendadas y refuerzo nutricional "
            "moderado para ayudar a la recuperación del follaje."
        )
        self.nivel_atencion = "Atención moderada"
        self.tipo_estado = "moderado"

    @Rule(
        Fact(senal="hojas_amarillas"),
        Fact(senal="crecimiento_debil"),
        NOT(Fact(senal="tierra_encharcada")),
        salience=9,
    )
    def deficiencia_nutricional_general(self):
        self.diagnostico = "Posible deficiencia nutricional (nitrógeno o nutrientes esenciales)."
        self.motivo = (
            "La combinación de hojas amarillas y crecimiento débil sin encharcamiento suele "
            "asociarse a falta de nutrientes."
        )
        self.recomendacion = (
            "Verifica el pH o la condición del sustrato y aporta nutrientes de forma gradual "
            "sin exceder las cantidades recomendadas."
        )
        self.abonos_insumos = (
            "Humus de lombriz, compost maduro o fertilizante balanceado aplicado en el suelo "
            "húmedo (nunca sobre sustrato seco)."
        )
        self.nivel_atencion = "Atención moderada"
        self.tipo_estado = "moderado"

    @Rule(
        Fact(senal="poca_luz"),
        NOT(Fact(senal="tierra_encharcada")),
        salience=8,
    )
    def falta_luminosidad(self):
        self.diagnostico = "Posible déficit de luz solar."
        self.motivo = (
            "La planta muestra falta de luz o sombra constante sin exceso de agua en el suelo."
        )
        self.recomendacion = (
            "Acércala gradualmente a una zona con mayor luz natural y gira la maceta de vez "
            "en cuando para un crecimiento parejo."
        )
        self.abonos_insumos = (
            "Mantén dosis ligeras de abono orgánico; si hay poca luz, un exceso de fertilizante "
            "puede no aprovecharse bien."
        )
        self.nivel_atencion = "Revisión preventiva"
        self.tipo_estado = "preventivo"

    @Rule(
        Fact(senal="suelo_seco_compactado"),
        NOT(Fact(senal="exceso_sol")),
        salience=8,
    )
    def deficit_hidrico(self):
        self.diagnostico = "Posible déficit hídrico o sustrato compactado."
        self.motivo = (
            "El sustrato seco, duro o agrietado dificulta que el agua llegue de forma uniforme "
            "a las raíces."
        )
        self.recomendacion = (
            "Afloja suavemente la capa superficial sin lastimar raíces y realiza un riego "
            "profundo y pausado para que el agua penetre."
        )
        self.abonos_insumos = (
            "Compost o materia orgánica para mejorar la retención de humedad y la estructura "
            "del suelo tras rehidratar."
        )
        self.nivel_atencion = "Atención moderada"
        self.tipo_estado = "moderado"


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        cultivo_key = request.form.get("cultivo", "general_maceta")
        clima_key = request.form.get("clima", "templado")
        seleccionadas = request.form.getlist("senales")

        cultivos_map = dict(CULTIVOS_DISPONIBLES)
        climas_map = dict(CLIMAS_DISPONIBLES)
        senales_map = dict(SENALES_DISPONIBLES)

        cultivo_valid = cultivo_key if cultivo_key in cultivos_map else "general_maceta"
        clima_valid = clima_key if clima_key in climas_map else "templado"
        senales_validas = [s for s in seleccionadas if s in senales_map]

        engine = AsistenteHuerto()
        engine.reset()
        engine.declare(Fact(cultivo=cultivo_valid))
        engine.declare(Fact(clima=clima_valid))
        for senal in senales_validas:
            engine.declare(Fact(senal=senal))
        engine.run()

        return render_template(
            "resultado.html",
            cultivo_nombre=cultivos_map[cultivo_valid],
            clima_nombre=climas_map[clima_valid],
            diagnostico=engine.diagnostico,
            motivo=engine.motivo,
            recomendacion=engine.recomendacion,
            abonos_insumos=engine.abonos_insumos,
            nivel_atencion=engine.nivel_atencion,
            tipo_estado=engine.tipo_estado,
            senales=[senales_map[s] for s in senales_validas],
        )

    return render_template(
        "index.html",
        cultivos=CULTIVOS_DISPONIBLES,
        climas=CLIMAS_DISPONIBLES,
        senales=SENALES_DISPONIBLES,
    )


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)