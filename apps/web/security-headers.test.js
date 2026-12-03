import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';

import { describe, expect, it } from 'vitest';

const read = (file) => readFileSync(new URL(file, import.meta.url), 'utf8');

describe('cabeceras de seguridad de nginx', () => {
  const headers = read('./security-headers.conf');

  it('la CSP permite el guion en línea de index.html por su hash, y ningún otro', () => {
    const inlineScripts = [...read('./index.html').matchAll(/<script>([\s\S]*?)<\/script>/g)];
    expect(inlineScripts).toHaveLength(1);
    const hash = createHash('sha256').update(inlineScripts[0][1]).digest('base64');
    expect(headers, `Actualice el hash de script-src a 'sha256-${hash}'`).toContain(
      `'sha256-${hash}'`,
    );
    expect(headers).not.toMatch(/script-src[^;]*'unsafe-(inline|eval)'/);
  });

  it('impide incrustar la web en otro sitio y adivinar tipos de archivo', () => {
    expect(headers).toContain("frame-ancestors 'none'");
    expect(headers).toContain('X-Content-Type-Options "nosniff"');
  });

  it('se aplican en cada location que sirve la web (add_header no se hereda)', () => {
    const template = read('./nginx.conf.template');
    const include = 'include /etc/nginx/security-headers.conf;';
    expect(template.split(include)).toHaveLength(3);
  });
});
