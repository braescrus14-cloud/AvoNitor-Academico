import { Component } from 'react';

import { Button } from '@/components/ui/Button';
import { Icon } from '@/components/ui/Icon';
import { isChunkLoadError } from './screenError';

/**
 * Atrapa los errores al pintar una pantalla para que la aplicación no quede en blanco: en su
 * lugar muestra un aviso con **Reintentar** (o **Recargar** si falló la descarga del código) y
 * el menú sigue funcionando. Al cambiar `resetKey` (la ruta) se vuelve a intentar sola, así
 * que basta con ir a otra pantalla.
 *
 * Tiene que ser un componente de clase: React solo atrapa errores de render con
 * `getDerivedStateFromError`.
 *
 * Con `fullPage` el aviso ocupa la página: es el de la raíz, cuando falló algo fuera de las
 * pantallas (la barra superior, el inicio de sesión) y no hay menú que siga en pie.
 *
 * @extends {Component<{ resetKey?: string, fullPage?: boolean, children: import('react').ReactNode }, { error: unknown }>}
 */
export class ScreenErrorBoundary extends Component {
  state = { error: null, resetKey: this.props.resetKey };

  static getDerivedStateFromError(error) {
    return { error };
  }

  static getDerivedStateFromProps(props, state) {
    // Otra ruta es otra pantalla: el error de la anterior no aplica.
    if (props.resetKey !== state.resetKey) return { error: null, resetKey: props.resetKey };
    return null;
  }

  componentDidCatch(error, info) {
    // Se registra con la pila de componentes para poder reportarlo; no se silencia.
    console.error('Error al pintar la pantalla', error, info.componentStack);
  }

  render() {
    const { error } = this.state;
    if (error === null) return this.props.children;
    const reload = isChunkLoadError(error) || this.props.fullPage;
    const notice = (
      <div className="state-error" role="alert">
        <Icon name={reload ? 'refresh' : 'alert'} size={24} />
        <p>
          <strong>
            {reload ? 'Hay una versión nueva de AvoNitor.' : 'Esta pantalla tuvo un problema.'}
          </strong>
          <span className="muted">
            {reload
              ? ' Recargue la página para seguir.'
              : ' El resto de la aplicación sigue funcionando; puede abrir otra sección.'}
          </span>
        </p>
        {reload ? (
          <Button variant="secondary" size="sm" icon="refresh" onClick={() => location.reload()}>
            Recargar
          </Button>
        ) : (
          <Button
            variant="secondary"
            size="sm"
            icon="history"
            onClick={() => this.setState({ error: null })}
          >
            Reintentar
          </Button>
        )}
      </div>
    );
    return this.props.fullPage ? <main className="screen-error-page">{notice}</main> : notice;
  }
}
