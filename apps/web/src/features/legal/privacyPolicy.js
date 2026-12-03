import { LEGAL_ENTITY, LEGAL_VERSION } from '@/lib/legal';

const { responsible, unit, nit, address, phone, dataEmail } = LEGAL_ENTITY;

/**
 * Política de tratamiento de datos personales de AvoNitor (Ley 1581 de 2012 y Decreto
 * 1377 de 2013, compilado en el Decreto 1074 de 2015). Cada sección tiene `id` (ancla del
 * índice), `title` y `body`: un texto es un párrafo y una lista de textos es una lista.
 *
 * Un texto con `[POR COMPLETAR: …]` lleva un dato que no está en el repositorio y que la
 * institución debe confirmar antes de publicar: no se inventa.
 */
export const PRIVACY_POLICY = {
  title: 'Política de tratamiento de datos personales',
  summary:
    'Qué datos recoge AvoNitor, para qué los usa, con quién los comparte, cómo los protege y cómo puede ejercer sus derechos.',
  sections: [
    {
      id: 'en-resumen',
      title: 'En resumen',
      body: [
        [
          `Quién responde por sus datos: ${responsible}, a través del ${unit}.`,
          'Qué datos: los de su cuenta (nombre, correo y rol), la ubicación y el mapa de la finca, las lecturas de los sensores y lo que usted registra en la plataforma.',
          'Para qué: para que la plataforma funcione (ver la finca, recomendar y controlar el riego, avisar de riesgos) y para la investigación del CIAI, siempre de forma agregada o sin datos de contacto.',
          'Sus derechos: conocer, actualizar, corregir y pedir que se borren sus datos, revocar su autorización y quejarse ante la Superintendencia de Industria y Comercio (SIC).',
          `Cómo ejercerlos: escriba a ${dataEmail}. Las consultas se responden en máximo 10 días hábiles y los reclamos en máximo 15.`,
        ],
      ],
    },
    {
      id: 'responsable',
      title: '1. Responsable del tratamiento',
      body: [
        [
          `Responsable: ${responsible}, a través del ${unit} y del Equipo de Desarrollo de AvoNitor.`,
          `NIT: ${nit}.`,
          `Dirección: ${address}, Colombia.`,
          `Teléfono: ${phone}.`,
          `Correo para asuntos de datos personales: ${dataEmail}.`,
          `Área que atiende las consultas y los reclamos sobre AvoNitor: el ${unit}, que coordina el proyecto.`,
        ],
        'AvoNitor es un proyecto de investigación de las UTS. Esta política complementa la Política de Tratamiento de la Información de las UTS (Acuerdo 01-009 del 16 de abril de 2021 del Consejo Directivo, publicada en www.uts.edu.co). Si hay alguna diferencia, prevalece la institucional.',
      ],
    },
    {
      id: 'marco-legal',
      title: '2. Marco legal',
      body: [
        'Tratamos los datos conforme al artículo 15 de la Constitución Política de Colombia, la Ley Estatutaria 1581 de 2012, el Decreto 1377 de 2013 (compilado en el Decreto Único Reglamentario 1074 de 2015) y las normas que los modifiquen, con los principios de legalidad, finalidad, libertad, veracidad, transparencia, acceso y circulación restringida, seguridad y confidencialidad.',
      ],
    },
    {
      id: 'autorizacion',
      title: '3. Su autorización',
      body: [
        'En AvoNitor no hay registro abierto: la coordinación del proyecto crea cada cuenta con el nombre y el correo que la persona le entrega, y al crearla le indica dónde puede leer esta política.',
        'Al ingresar a la plataforma y usarla, usted autoriza el tratamiento de sus datos para las finalidades de esta política. Puede leerla en cualquier momento, también antes de ingresar, desde el enlace de la pantalla de ingreso.',
        'Puede revocar esa autorización cuando quiera, con el procedimiento de la sección «Consultas y reclamos». Si la revoca, la cuenta se desactiva, porque sin esos datos la plataforma no puede funcionar.',
      ],
    },
    {
      id: 'datos',
      title: '4. Datos que tratamos',
      body: [
        [
          'Cuenta: nombre, correo electrónico, rol (administrador agrícola o administrador del sistema), fincas asignadas, estado de la cuenta y fecha del último ingreso. La contraseña nunca se guarda en texto plano: solo se guarda una huella cifrada (hash) que no permite recuperarla.',
          'Finca y nodos: nombre y municipio de la finca, su ubicación (latitud y longitud), los lotes y el nombre y la ubicación de cada nodo. La ubicación de la finca puede identificar a su titular, por eso la tratamos como dato personal.',
          'Levantamiento de la finca: el lindero, los lotes, las tuberías, las válvulas, las hileras y los sitios de los nodos que el administrador marca con el GPS de su celular, con la precisión de cada marca y su fecha. La ubicación del celular se lee solo mientras está abierta la pantalla de levantamiento y el GPS encendido, se queda en el navegador y solo se envía al servidor la de los puntos que la persona marca y guarda. Si no hay red en el campo, lo marcado queda guardado en ese navegador hasta que se envía.',
          'Datos del cultivo: lecturas de los sensores (humedad y temperatura del suelo y del aire, entre otras), registros de pH, riegos (también los hechos a mano que alguien anota, con su fecha, duración, litros y nota), alertas, recomendaciones del modelo y reportes.',
          'Lo que usted hace en la plataforma: quién registró un pH o un riego a mano, quién ordenó o detuvo un riego, quién cambió la configuración de riego de un nodo, quién respondió si una alerta fue útil y quién creó un reporte, con la fecha de cada acción.',
          'Registros técnicos: fecha y hora de acceso, dirección IP y navegador en los registros del servidor. La IP también se usa, por unos minutos, para limitar los intentos fallidos de ingreso y frenar a quien intenta adivinar contraseñas.',
        ],
        'No solicitamos datos sensibles (origen étnico, orientación política, convicciones religiosas, salud, vida sexual ni datos biométricos) ni datos de pago. No los escriba en notas ni reportes.',
        'La clave del Wi-Fi de la finca que se escribe en el portal de configuración de un nodo se guarda solo en la memoria de ese nodo; no llega a nuestros servidores.',
      ],
    },
    {
      id: 'finalidades',
      title: '5. Finalidades',
      body: [
        [
          'Crear y administrar su cuenta, verificar su identidad y proteger el acceso.',
          'Mostrar el estado de su finca, recomendar y controlar el riego y avisarle ante condiciones de riesgo.',
          'Saber quién hizo cada registro o acción, para que los datos del cultivo sean confiables y para revisar lo ocurrido si algo falla.',
          'Entrenar y evaluar los modelos de inteligencia artificial del proyecto con los datos del cultivo, preferiblemente sin datos de contacto y de forma agregada.',
          'Elaborar reportes de la finca y estadísticas, informes y publicaciones académicas del CIAI, siempre de forma agregada o anonimizada: nunca se publica el nombre, el correo ni la ubicación exacta de una finca sin autorización expresa.',
          'Contactarle sobre el funcionamiento del sistema y cumplir obligaciones legales e institucionales.',
        ],
        'No vendemos sus datos ni los usamos para publicidad.',
      ],
    },
    {
      id: 'menores',
      title: '6. Niñas, niños y adolescentes',
      body: [
        'AvoNitor está dirigido a personas adultas que manejan fincas y a la comunidad universitaria. No creamos cuentas para menores de 18 años ni recolectamos a propósito sus datos. Si nos enteramos de que se registraron datos de un menor, los borraremos, salvo que su representante legal los autorice conforme al artículo 7 de la Ley 1581 de 2012.',
      ],
    },
    {
      id: 'derechos',
      title: '7. Sus derechos',
      body: [
        [
          'Conocer, actualizar y rectificar sus datos personales.',
          'Solicitar prueba de la autorización que otorgó.',
          'Ser informado sobre el uso que se ha dado a sus datos.',
          'Revocar la autorización o pedir la supresión de sus datos cuando no exista un deber legal o contractual de conservarlos.',
          'Acceder gratuitamente a sus datos.',
          'Presentar quejas ante la Superintendencia de Industria y Comercio (SIC), una vez agotado el trámite de consulta o reclamo ante el responsable.',
        ],
        'Pueden ejercer estos derechos el titular, sus herederos, su representante o apoderado (demostrándolo) y quien el titular haya designado a su favor.',
      ],
    },
    {
      id: 'consultas',
      title: '8. Consultas y reclamos',
      body: [
        `Escriba a ${dataEmail} con su nombre, su correo de la cuenta, la solicitud concreta (qué quiere conocer, corregir o borrar) y un medio para responderle. Si actúa en nombre de otra persona, adjunte el documento que lo demuestra. El trámite es gratuito.`,
        [
          'Consultas (qué datos tenemos y cómo los usamos): se responden en máximo diez (10) días hábiles desde que se reciben. Si no se alcanza, le avisaremos el motivo y la respuesta llegará en máximo cinco (5) días hábiles más.',
          'Reclamos (corregir, actualizar o borrar datos, revocar la autorización o denunciar un incumplimiento): se atienden en máximo quince (15) días hábiles desde que se reciben. Si no se alcanza, le avisaremos el motivo y la respuesta llegará en máximo ocho (8) días hábiles más.',
          'Si al reclamo le falta información, le pediremos completarla dentro de los cinco (5) días hábiles siguientes. Si pasan dos (2) meses sin que la complete, se entiende que desistió del reclamo.',
          'Mientras se resuelve un reclamo, sus datos quedan marcados como «reclamo en trámite».',
        ],
        'Si no queda satisfecho con la respuesta, puede acudir a la Superintendencia de Industria y Comercio (www.sic.gov.co).',
      ],
    },
    {
      id: 'seguridad',
      title: '9. Medidas de seguridad',
      body: [
        'Aplicamos medidas técnicas y administrativas razonables: cuentas personales creadas por la coordinación, contraseñas guardadas con funciones de hash, límite de intentos de ingreso, roles y permisos por función (cada persona ve solo las fincas que le asignaron), conexiones cifradas, validación de todo lo que llega de los nodos y de la web, y claves de los servicios fuera del código fuente.',
        'El control del riego tiene salvaguardas propias: la válvula arranca cerrada, nunca queda abierta más del tiempo indicado y se cierra si se pierde la conexión.',
        'Ningún sistema es infalible. Si ocurre un incidente que ponga en riesgo sus datos, lo informaremos a la Superintendencia de Industria y Comercio, como exige la ley, y avisaremos a las personas afectadas.',
      ],
    },
    {
      id: 'encargados',
      title: '10. Proveedores, encargados y transferencias',
      body: [
        'Para operar usamos los siguientes servicios, que tratan datos por cuenta nuestra (encargados) y solo para prestarnos su servicio:',
        [
          'Servidores propios del CIAI, donde funcionan la página web y los servicios de AvoNitor.',
          'Supabase: base de datos (PostgreSQL) donde se guardan la cuenta, la finca y los datos del cultivo. País donde se alojan los datos: Estados Unidos (Ohio, región us-east-2 de AWS).',
          'EMQX Cloud: servicio de mensajería (MQTT) por el que los nodos envían sus lecturas y reciben las órdenes de riego, alojado en Norteamérica. Por ahí solo pasan lecturas de sensores, el estado de los nodos y las órdenes, sin nombres, correos ni otros datos de la cuenta.',
          'Cloudflare: conecta la página web con internet de forma segura y la protege de ataques. Como toda la navegación pasa por su red, procesa su dirección IP y el tráfico entre su navegador y nuestros servidores.',
          'Open-Meteo: para el pronóstico del clima, el servidor le envía solo las coordenadas de la finca, sin nombre, correo ni ningún otro dato de la cuenta.',
        ],
        'Algunos de estos servicios guardan o procesan datos fuera de Colombia, principalmente en Estados Unidos. Ese envío a un encargado en otro país se llama transmisión internacional. La hacemos solo con proveedores que se comprometen a proteger los datos y a usarlos únicamente para prestarnos el servicio, y hacia países que la Superintendencia de Industria y Comercio reconoce con un nivel adecuado de protección o con las garantías que exige la ley (artículo 26 de la Ley 1581 de 2012 y Decreto 1074 de 2015).',
        'No entregamos sus datos a otras personas o entidades para que los usen por su cuenta, salvo que lo ordene una autoridad competente.',
      ],
    },
    {
      id: 'almacenamiento-local',
      title: '11. Cookies y almacenamiento local',
      body: [
        'AvoNitor no usa cookies propias, ni cookies de publicidad, ni herramientas de rastreo o analítica de terceros. El navegador guarda localmente (localStorage) solo lo necesario para funcionar:',
        [
          'La sesión, para que no deba entrar cada vez que abre la aplicación en el campo. Se borra al cerrar sesión o cuando la sesión vence.',
          'La preferencia de modo claro u oscuro.',
          'La última finca que estaba viendo, para quien ve varias.',
          'El borrador del levantamiento de la finca y los puntos marcados que aún no se han podido enviar por falta de red.',
          'Si cada persona que entra en ese navegador ya vio la guía de primer uso, para no mostrársela otra vez. No sale del navegador.',
        ],
        'Cloudflare puede poner cookies técnicas de seguridad para distinguir a una persona de un programa automático; no se usan para publicidad.',
        'Puede borrar estos datos desde la configuración del navegador; tendrá que iniciar sesión de nuevo y perderá lo marcado en el levantamiento que no se haya enviado. En un equipo compartido, cierre sesión al terminar.',
      ],
    },
    {
      id: 'conservacion',
      title: '12. Cuánto tiempo guardamos los datos',
      body: [
        [
          'Datos de la cuenta: mientras usted esté vinculado al proyecto. Cuando termina la vinculación, la cuenta se desactiva y ya no se puede ingresar con ella.',
          'Datos del cultivo: mientras sirvan a las finalidades de esta política o lo exijan las normas de archivo de las UTS. Cuando ya no se necesite saber quién los registró, se conservan solo de forma agregada o anonimizada para la investigación.',
          'Registros técnicos: solo el tiempo necesario para la seguridad y el diagnóstico de fallas.',
        ],
        'Si pide la supresión de sus datos y no hay un deber legal de conservarlos, los borraremos o los separaremos de los registros del cultivo para que ya no lo identifiquen.',
      ],
    },
    {
      id: 'vigencia',
      title: '13. Vigencia y cambios',
      body: [
        `Esta versión rige desde el ${LEGAL_VERSION}. Las bases de datos de AvoNitor se mantienen mientras dure el proyecto y sigan vigentes las finalidades de esta política.`,
        'Si esta política cambia de forma sustancial (por ejemplo, si se tratan datos nuevos o se agrega una finalidad), se lo informaremos en la plataforma antes de aplicar el cambio y le pediremos aceptarla de nuevo en su siguiente ingreso. La versión vigente siempre estará publicada en esta página.',
      ],
    },
  ],
};
