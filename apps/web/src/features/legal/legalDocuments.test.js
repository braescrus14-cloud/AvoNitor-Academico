import { describe, expect, it } from 'vitest';

import { LEGAL_ENTITY, LEGAL_VERSION } from '@/lib/legal';

import { PRIVACY_POLICY } from './privacyPolicy';
import { TERMS_OF_USE } from './termsOfUse';

/** Todo el texto de un documento, para buscar en él lo que la ley exige que diga. */
const fullText = (legalDocument) =>
  legalDocument.sections.flatMap((section) => [section.title, ...section.body.flat()]).join(' ');

describe.each([
  ['política de datos', PRIVACY_POLICY],
  ['términos de uso', TERMS_OF_USE],
])('%s', (_name, legalDocument) => {
  it('no repite anclas: cada entrada del índice lleva a una sola sección', () => {
    const ids = legalDocument.sections.map((section) => section.id);
    expect(new Set(ids).size).toBe(ids.length);
    ids.forEach((id) => expect(id).toMatch(/^[a-z0-9-]+$/));
  });

  it('no deja secciones vacías', () => {
    legalDocument.sections.forEach((section) => {
      expect(section.body.flat().every((text) => text.trim().length > 0)).toBe(true);
    });
  });
});

describe('política de tratamiento de datos (Ley 1581 de 2012, Decreto 1377 de 2013)', () => {
  const text = fullText(PRIVACY_POLICY);

  it('identifica al responsable y el canal para ejercer los derechos', () => {
    expect(text).toContain(LEGAL_ENTITY.responsible);
    expect(text).toContain(LEGAL_ENTITY.nit);
    expect(text).toContain(LEGAL_ENTITY.dataEmail);
  });

  it('incluye finalidades, derechos del titular, procedimiento y vigencia', () => {
    const titles = PRIVACY_POLICY.sections.map((section) => section.title).join(' ');
    ['Finalidades', 'derechos', 'Consultas y reclamos', 'Vigencia'].forEach((required) =>
      expect(titles).toContain(required),
    );
  });

  it('declara los plazos legales de consultas (10 días) y reclamos (15 días)', () => {
    expect(text).toContain('diez (10) días hábiles');
    expect(text).toContain('quince (15) días hábiles');
  });

  it('informa qué guarda el navegador y que la ubicación de la finca es dato personal', () => {
    expect(text).toContain('localStorage');
    expect(text).toMatch(/ubicación de la finca puede identificar/);
  });

  it('nombra cada cosa que la web guarda en el navegador', () => {
    const storage = PRIVACY_POLICY.sections.find(
      (section) => section.id === 'almacenamiento-local',
    );
    const storageText = storage.body.flat().join(' ');
    // Una por clave de localStorage: sesión, tema, finca actual, levantamiento y guía.
    [
      'sesión',
      'modo claro u oscuro',
      'última finca',
      'levantamiento',
      'guía de primer uso',
    ].forEach((use) => expect(storageText).toContain(use));
  });

  it('dice cómo se obtiene la autorización y cómo revocarla (Decreto 1377, arts. 7 y 9)', () => {
    const titles = PRIVACY_POLICY.sections.map((section) => section.title).join(' ');
    expect(titles).toContain('autorización');
    expect(text).toMatch(/revocar esa autorización/);
  });

  it('nombra a los encargados y avisa la transmisión internacional (Ley 1581, art. 26)', () => {
    ['Supabase', 'EMQX Cloud', 'Cloudflare', 'Open-Meteo', 'servidores propios del CIAI'].forEach(
      (provider) => expect(text.toLowerCase()).toContain(provider.toLowerCase()),
    );
    expect(text).toContain('transmisión internacional');
  });

  it('incluye los riegos hechos a mano entre los datos del cultivo', () => {
    expect(text).toMatch(/riegos \(también los hechos a mano.*duración, litros y nota\)/);
  });

  it('declara desde cuándo rige y dónde quejarse (Decreto 1377, art. 13)', () => {
    expect(text).toContain(`rige desde el ${LEGAL_VERSION}`);
    expect(text).toContain('Superintendencia de Industria y Comercio');
  });
});

describe('términos y condiciones de uso', () => {
  const text = fullText(TERMS_OF_USE);

  it('deja claro que la decisión agronómica y la supervisión del riego son de la finca', () => {
    expect(text).toContain('no reemplazan el criterio agronómico');
    expect(text).toMatch(/riego automático.*Revíselo/);
    expect(text).toContain('piloto');
  });

  it('declara la ley colombiana, la aceptación electrónica y que los datos son de la finca', () => {
    expect(text).toContain('República de Colombia');
    expect(text).toContain('Ley 527 de 1999');
    expect(text).toContain('siguen siendo de quien la maneja');
  });
});
