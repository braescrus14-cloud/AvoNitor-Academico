import { readFileSync } from 'node:fs';

import { describe, expect, it } from 'vitest';

const read = (file) => readFileSync(new URL(file, import.meta.url), 'utf8');

/** Requisitos mínimos de los servidores del CIAI (docs/despliegue/README.md). */
describe('imagen de la web para los servidores del CIAI', () => {
  const template = read('./nginx.conf.template');
  const dockerfile = read('./Dockerfile');

  it('escucha en 0.0.0.0 y en el puerto que fija el servidor (PORT)', () => {
    expect(template).toContain('listen 0.0.0.0:${PORT};');
    expect(dockerfile).toMatch(/ENV [^\n]*PORT=8080/);
  });

  it('tiene ruta de salud y el HEALTHCHECK la consulta con wget en ese puerto', () => {
    expect(template).toContain('location ~ ^/health(z)?$');
    expect(dockerfile).toContain('wget -q -O /dev/null "http://127.0.0.1:${PORT}/health"');
  });

  it('no redirige a HTTPS: Cloudflare pone la conexión segura', () => {
    expect(template).not.toMatch(/return 30[178] https/);
  });

  it('limita los intentos de inicio de sesión y de cambio de contraseña por cliente y responde 429 en JSON', () => {
    expect(template).toMatch(/limit_req_zone \$client_ip zone=login_per_client:\S+ rate=5r\/m;/);
    const login = template.match(/location ~ \^\/api\/v1\/auth\/\(login\|password\)\$ \{([^}]*)\}/);
    expect(login, 'falta la location del login').not.toBeNull();
    expect(login[1]).toContain('limit_req zone=login_per_client');
    expect(login[1]).toContain('limit_req zone=login_per_peer');
    expect(login[1]).toContain('limit_req_status 429;');
    expect(login[1]).toContain('proxy_pass $api_upstream;');
    expect(template).toMatch(/return 429 '\{"detail":"[^"]+"\}';/);
  });

  it('no corre como root y deja escribir la configuración a cualquier usuario', () => {
    const lastUser = [...dockerfile.matchAll(/^USER (\S+)/gm)].at(-1)[1];
    expect(lastUser).not.toBe('root');
    expect(dockerfile).toContain('chmod 1777 /etc/nginx/conf.d /var/cache/nginx');
  });
});
