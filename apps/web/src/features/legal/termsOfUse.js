import { LEGAL_ENTITY, LEGAL_VERSION } from '@/lib/legal';

const { responsible, unit, dataEmail } = LEGAL_ENTITY;

/**
 * Términos y condiciones de uso de AvoNitor. Misma forma que `PRIVACY_POLICY`: un texto
 * es un párrafo y una lista de textos es una lista.
 */
export const TERMS_OF_USE = {
  title: 'Términos y condiciones de uso',
  summary: 'Reglas para usar la presentación pública de AvoNitor y la plataforma de la finca.',
  sections: [
    {
      id: 'objeto',
      title: '1. Objeto y aceptación',
      body: [
        `Estos términos regulan el uso del sitio y de la plataforma AvoNitor, desarrollada por el Equipo de Desarrollo de AvoNitor en el ${unit} de las ${responsible}.`,
        'Al ingresar con su cuenta acepta estos términos y la política de tratamiento de datos personales. Esa aceptación por medios electrónicos tiene la misma validez que una firma en papel (Ley 527 de 1999). Si no está de acuerdo, no use la plataforma.',
      ],
    },
    {
      id: 'piloto',
      title: '2. Un piloto de investigación',
      body: [
        'AvoNitor es un proyecto de investigación e innovación de las UTS que se prueba en fincas piloto. Es gratuito y no es un producto comercial: sus funciones, sus modelos y sus pantallas pueden cambiar mientras el proyecto avanza.',
      ],
    },
    {
      id: 'servicio',
      title: '3. Qué ofrece AvoNitor',
      body: [
        [
          'Presentación pública: información del proyecto y una consola de demostración con datos simulados, que no corresponden a ninguna finca real.',
          'Plataforma (solo con cuenta): estado de la finca en vivo, histórico de variables, registro de pH y de riegos hechos a mano, recomendación y control del riego (a mano o automático), alertas, mapa de la finca, reportes, descarga de datos y administración del sistema según el rol.',
        ],
      ],
    },
    {
      id: 'cuentas',
      title: '4. Cuentas y roles',
      body: [
        [
          'No hay registro abierto: las cuentas las crea la coordinación o el administrador del sistema.',
          'Hay dos roles. El administrador agrícola ve y maneja solo las fincas que le asignaron. El administrador del sistema, además, gestiona usuarios, nodos y servicios. Cada rol ve y hace solo lo que le corresponde.',
          'La cuenta es personal e intransferible. Mantenga su contraseña en reserva, cámbiela si se la dieron temporal, cierre sesión en equipos compartidos y avise de inmediato a la coordinación si sospecha un acceso indebido.',
          'Usted responde por las acciones hechas con su cuenta, incluidas las órdenes de riego y los datos que registra.',
        ],
      ],
    },
    {
      id: 'riego',
      title: '5. Recomendaciones y control del riego',
      body: [
        'Las recomendaciones del modelo de inteligencia artificial son una ayuda para decidir y no reemplazan el criterio agronómico de quien maneja la finca. La decisión de regar, y la responsabilidad sobre el cultivo, siguen siendo de la finca.',
        'Si activa el riego automático, el sistema abre y cierra la válvula sin que nadie lo ordene en ese momento. Revíselo con frecuencia, igual que revisaría un riego a mano: confirme que el agua llega, que no hay fugas y que el cultivo responde como se espera.',
        'Las lecturas pueden fallar por un sensor dañado, sin batería o sin señal. Revise el estado de los nodos antes de decidir y avise a la coordinación si un dato no corresponde con lo que ve en el campo.',
        'El sistema limita cada riego al tiempo indicado y cierra la válvula si se pierde la conexión. La instalación hidráulica, las válvulas, la fuente de agua y su mantenimiento son responsabilidad de la finca.',
      ],
    },
    {
      id: 'uso-aceptable',
      title: '6. Uso aceptable',
      body: [
        'No está permitido:',
        [
          'Intentar acceder a cuentas, fincas o información sin autorización, o evadir los controles de seguridad y de permisos.',
          'Enviar datos falsos haciéndose pasar por un nodo, alterar el firmware para saltarse las salvaguardas del riego o manipular los mensajes MQTT.',
          'Registrar a propósito datos falsos del cultivo (pH, riegos, respuestas a alertas), porque dañan las recomendaciones y la investigación.',
          'Sobrecargar deliberadamente el servicio (descargas masivas automatizadas, ataques de denegación de servicio, etc.).',
          'Escribir en notas o reportes datos personales de terceros sin su autorización, o datos sensibles.',
        ],
      ],
    },
    {
      id: 'datos-finca',
      title: '7. Los datos de su finca',
      body: [
        'Los datos de cada finca siguen siendo de quien la maneja. El proyecto los usa solo para las finalidades de la política de tratamiento de datos personales: hacer funcionar la plataforma y la investigación del CIAI, en publicaciones siempre de forma agregada o anonimizada.',
        'Puede descargar los datos de sus nodos desde la plataforma y pedir una copia, una corrección o su eliminación con el procedimiento de la política de datos.',
      ],
    },
    {
      id: 'propiedad-intelectual',
      title: '8. Propiedad intelectual',
      body: [
        'El software, el firmware, los modelos, la marca y el logo de AvoNitor pertenecen a su equipo de desarrollo según la licencia del proyecto y el reglamento de propiedad intelectual de las UTS.',
      ],
    },
    {
      id: 'disponibilidad',
      title: '9. Disponibilidad',
      body: [
        'Procuramos que la plataforma esté disponible y protegida, pero por ser un piloto no garantizamos que funcione sin interrupciones. Puede haber pausas por mantenimiento, fallas de conexión en el campo o caídas de servicios de terceros (internet, base de datos, mensajería, clima). Si la plataforma no responde, el riego debe poder manejarse a mano en la finca.',
      ],
    },
    {
      id: 'responsabilidad',
      title: '10. Limitación de responsabilidad',
      body: [
        'En la medida permitida por la ley, las UTS y el equipo del proyecto no responden por pérdidas del cultivo, del agua o de la producción derivadas de decisiones tomadas solo con la información de la plataforma, de un riego automático que nadie supervisó, de su uso indebido, de fallas de la instalación de la finca o de fallas de servicios de terceros.',
      ],
    },
    {
      id: 'suspension',
      title: '11. Suspensión de cuentas',
      body: [
        'La coordinación puede desactivar una cuenta cuando termine la vinculación con el proyecto, a solicitud de su titular o por incumplimiento de estos términos.',
      ],
    },
    {
      id: 'cambios',
      title: '12. Cambios, ley aplicable y contacto',
      body: [
        `Esta versión rige desde el ${LEGAL_VERSION}. Podemos actualizar estos términos; la versión vigente estará siempre publicada en esta página y los cambios sustanciales se informarán en la plataforma.`,
        'Estos términos se rigen por las leyes de la República de Colombia. Cualquier diferencia se intentará resolver primero de forma directa con la coordinación del proyecto.',
        `Para dudas escriba a ${dataEmail}.`,
      ],
    },
  ],
};
