// TA-GUARDIAS-2: calendario anual de guardias con el diseño del calendario oficial (solo presentación). Colores por
// defecto de la hoja (PIO naranja, RITA amarillo, OTRA verde) y texto del día en oscuro salvo que no llegue a 4,5.
import { describe, test } from 'node:test';
import assert from 'node:assert/strict';
import {
  COLOR_FARMACIA_GUARDIA, COLOR_GUARDIA_OFICIAL, TEXTO_OSCURO_GUARDIA, contrasteHex, luminanciaHex, textoDiaGuardia,
} from '../rrhh/guardias.ts';

describe('TA-GUARDIAS-2: colores del calendario oficial', () => {
  test('paleta oficial: PIO naranja, RITA amarillo, OTRA verde; distinta entre sí; la de la aplicación no cambia', () => {
    assert.deepEqual(COLOR_GUARDIA_OFICIAL, { PIO: '#f07d2c', RITA: '#f9c84a', OTRA: '#8dbf7f' });
    assert.equal(new Set(Object.values(COLOR_GUARDIA_OFICIAL)).size, 3);
    assert.deepEqual(COLOR_FARMACIA_GUARDIA, { PIO: '#6d2e6b', RITA: '#6b7518', OTRA: '#c9cec9' });
  });
  test('contraste WCAG: blanco/negro 21, mismo color 1, simétrico', () => {
    assert.equal(Math.round(contrasteHex('#ffffff', '#000000')), 21);
    assert.equal(contrasteHex('#f07d2c', '#f07d2c'), 1);
    assert.equal(contrasteHex('#f07d2c', '#18211e'), contrasteHex('#18211e', '#f07d2c'));
    assert.ok(luminanciaHex('#ffffff') > 0.99 && luminanciaHex('#000000') === 0);
  });
  test('texto del día: oscuro sobre los tres colores oficiales (contraste ≥ 4,5)', () => {
    for (const c of Object.values(COLOR_GUARDIA_OFICIAL)) {
      assert.equal(textoDiaGuardia(c), TEXTO_OSCURO_GUARDIA, c);
      assert.ok(contrasteHex(c, TEXTO_OSCURO_GUARDIA) >= 4.5, c);
    }
  });
  test('texto del día: blanco si el oscuro no llega a 4,5 (también cuando el blanco tampoco llega)', () => {
    assert.equal(textoDiaGuardia('#6d2e6b'), '#ffffff');
    assert.equal(textoDiaGuardia('#000000'), '#ffffff');
    // Gris medio: el oscuro se queda por debajo de 4,5 → blanco, aunque el blanco tenga aún menos contraste.
    const gris = '#848484';
    assert.ok(contrasteHex(gris, TEXTO_OSCURO_GUARDIA) < 4.5);
    assert.ok(contrasteHex(gris, '#ffffff') < contrasteHex(gris, TEXTO_OSCURO_GUARDIA));
    assert.equal(textoDiaGuardia(gris), '#ffffff');
    assert.equal(textoDiaGuardia('#ffffff'), TEXTO_OSCURO_GUARDIA);
  });
});
