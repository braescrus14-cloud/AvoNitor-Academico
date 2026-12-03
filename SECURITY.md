# Seguridad

- No publiques vulnerabilidades en issues abiertos: escríbele directamente a la coordinación.
- Los secretos solo viven en `.env` locales y en las variables de entorno del servidor.
- Si un secreto llega al repositorio, se considera comprometido: se rota de inmediato.
- El control de riego tiene salvaguardas en el firmware (tiempo máximo, apagado al perder
  conexión); ningún cambio puede quitarlas sin aprobación de la coordinación.
