import { useState } from 'react';

import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';

/**
 * Lo que sigue al crear una finca: elegir qué agricultores la verán y pasar a verla. En las
 * pruebas del 23/11 no se encontraba cómo vincular una finca nueva a un agricultor (se hacía
 * aparte, en Usuarios); aquí queda en el mismo paso. Las casillas usan el estilo de
 * `FarmPicker`.
 *
 * @param {{
 *   farm: { id: string, name: string },
 *   farmers: { id: number, name: string, email: string, farm_ids?: string[] }[],
 *   onAssign: (userIds: number[]) => void,
 *   onView: () => void,
 *   onClose: () => void,
 *   isSaving: boolean,
 * }} props `farmers`: agricultores a los que se les puede asignar.
 */
export function NewFarmCard({ farm, farmers, onAssign, onView, onClose, isSaving }) {
  const [userIds, setUserIds] = useState([]);

  function toggle(userId) {
    setUserIds((current) =>
      current.includes(userId) ? current.filter((id) => id !== userId) : [...current, userId],
    );
  }

  return (
    <Card
      eyebrow="Finca creada"
      title={`¿Quién verá «${farm.name}»?`}
      className="farms-create"
      action={
        <Button variant="ghost" size="sm" icon="close" onClick={onClose}>
          Cerrar
        </Button>
      }
    >
      <div className="stack-sm">
        {farmers.length === 0 ? (
          <p className="muted">
            Todavía no hay agricultores. Créelos en Usuarios y márqueles esta finca.
          </p>
        ) : (
          <fieldset className="field farm-picker">
            <legend className="field__label">Agricultores que verán esta finca</legend>
            <p className="field__hint">
              Cada uno sigue viendo sus otras fincas. El administrador ya las ve todas.
            </p>
            <ul className="farm-picker__list">
              {farmers.map((farmer) => (
                <li key={farmer.id}>
                  <label className="farm-picker__option">
                    <input
                      type="checkbox"
                      checked={userIds.includes(farmer.id)}
                      onChange={() => toggle(farmer.id)}
                    />
                    <span>
                      <strong>{farmer.name}</strong>
                      <span className="muted"> · {farmer.email}</span>
                    </span>
                  </label>
                </li>
              ))}
            </ul>
          </fieldset>
        )}
        <div className="row">
          {farmers.length > 0 && (
            <Button
              icon="userPlus"
              onClick={() => onAssign(userIds)}
              disabled={isSaving || userIds.length === 0}
            >
              {isSaving ? 'Guardando…' : 'Darles acceso'}
            </Button>
          )}
          <Button variant="secondary" icon="trees" onClick={onView}>
            Ver esta finca ahora
          </Button>
        </div>
      </div>
    </Card>
  );
}
