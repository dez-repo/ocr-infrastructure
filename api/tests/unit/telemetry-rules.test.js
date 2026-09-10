'use strict';

import { test } from 'node:test';
import assert from 'node:assert/strict';

import { evaluate, hasAnyReading, readingsFrom } from '../../app/v1/use-cases/telemetry-rules.js';

test('readingsFrom understands the Forzy /get_s1 contract', () => {
  const readings = readingsFrom({ dados1: { Velocidade: 0.12, 'Aceleração': 0.03, Temperatura: 41 } });

  assert.deepEqual(readings, { temperature: 41, velocity: 0.12, acceleration: 0.03 });
});

test('readingsFrom understands the Motor_Forzy collection shape', () => {
  const readings = readingsFrom({ velocidade: 0.05, aceleracao: 0, temperatura: 33 });

  assert.deepEqual(readings, { temperature: 33, velocity: 0.05, acceleration: 0 });
});

test('readingsFrom yields no readings for an unknown payload', () => {
  const readings = readingsFrom({ message: 'Cannot GET /get_s1' });

  assert.equal(hasAnyReading(readings), false);
});

test('evaluate reports normal operation below every limit', () => {
  const result = evaluate({ temperature: 41, velocity: 0.12, acceleration: 0.03 });

  assert.equal(result.status, 'normal');
  assert.deepEqual(result.alerts, []);
});

test('evaluate escalates to the worst level using the Node-RED limits', () => {
  const result = evaluate({ temperature: 88, velocity: 0.6, acceleration: 0.1 });

  assert.equal(result.status, 'alarme');
  assert.deepEqual(result.levels, { temperature: 'alarme', velocity: 'atencao', acceleration: 'normal' });
  assert.deepEqual(result.alerts, ['Temperatura ALTA: 88', 'Velocidade elevada: 0.6']);
});
