/**
 * Pasos de la guía de primer uso, en palabras sencillas: quienes usan la plataforma son
 * agricultores, y en las pruebas del 24/11 se pidió una guía inicial para el administrador
 * y para el agricultor. Cada paso nombra el botón tal como se ve en la barra.
 */

const WELCOME = {
  icon: 'sprout',
  title: 'Le damos la bienvenida',
  text:
    'Aquí ve cómo está su cultivo de aguacate y cuándo conviene regar. Esta guía toma un ' +
    'minuto y puede saltarla cuando quiera.',
};

const FARM = {
  icon: 'trees',
  title: 'Finca: su cultivo de un vistazo',
  text:
    'El mapa muestra cada nodo con la humedad del suelo. Verde es normal, amarillo pide ' +
    'revisar y rojo pide atender ya. Toque un nodo para ver sus datos.',
};

const IRRIGATION = {
  icon: 'drop',
  title: 'Riego: regar con un botón',
  text:
    'En Riego ve si el modelo recomienda regar. Puede regar usted o dejar el modo ' +
    'automático. La válvula siempre se cierra sola al terminar.',
};

const ALERTS = {
  icon: 'bell',
  title: 'Alertas: lo que necesita atención',
  text:
    'La campana avisa si el suelo está muy seco o un nodo dejó de enviar datos. El número ' +
    'rojo dice cuántas alertas no ha visto.',
};

const NODES = {
  icon: 'chip',
  title: 'Nodos: los sensores del campo',
  text:
    'Cada nodo es una cajita en el lote que mide el suelo y el aire. Si uno sale «Sin ' +
    'conexión», revise que tenga energía y señal de Wi-Fi.',
};

const SYSTEM_FARMS = {
  icon: 'users',
  title: 'Sistema: fincas y agricultores',
  text:
    'En Sistema crea una finca con «Agregar finca», la asigna a cada agricultor y da de ' +
    'alta los nodos. El agricultor solo ve las fincas que usted le asigna.',
};

const SYSTEM_SURVEY = {
  icon: 'compass',
  title: 'Levantamiento: el terreno de la finca',
  text:
    'Dibuje el lindero, los lotes y la tubería tocando el plano o caminando la finca con el ' +
    'GPS del celular. Con eso el mapa muestra la finca real.',
};

const DONE = {
  icon: 'checkCircle',
  title: 'Listo',
  text:
    'Puede volver a ver esta guía cuando quiera: toque la letra de su nombre, arriba a la ' +
    'derecha, y elija «Ver la guía».',
};

/**
 * Pasos de la guía para un rol. El administrador ve además Sistema y Levantamiento; un rol
 * desconocido ve la del agricultor, que es lo que la API le deja hacer como mínimo.
 *
 * @param {string | undefined} role `farmer` o `admin`.
 * @returns {{ icon: string, title: string, text: string }[]}
 */
export function guideSteps(role) {
  const common = [WELCOME, FARM, IRRIGATION, ALERTS, NODES];
  return role === 'admin' ? [...common, SYSTEM_FARMS, SYSTEM_SURVEY, DONE] : [...common, DONE];
}
