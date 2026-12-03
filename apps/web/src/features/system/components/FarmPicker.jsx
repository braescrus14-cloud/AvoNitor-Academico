/**
 * Fincas que verá un agricultor nuevo (P-29): sin ninguna, su panel queda vacío. Casillas y
 * no una lista desplegable porque se pueden marcar varias y caben en el celular.
 *
 * @param {{
 *   farms: { id: string, name: string, municipality: string }[],
 *   value: string[],
 *   onChange: (farmIds: string[]) => void,
 * }} props `value`: identificadores públicos (`finca-uts`) marcados.
 */
export function FarmPicker({ farms, value, onChange }) {
  function toggle(farmId) {
    onChange(value.includes(farmId) ? value.filter((id) => id !== farmId) : [...value, farmId]);
  }

  return (
    <fieldset className="field farm-picker">
      <legend className="field__label">Fincas que puede ver</legend>
      <p className="field__hint">
        {farms.length === 0
          ? 'No hay fincas registradas todavía: sin una, el agricultor no vería datos.'
          : 'Marque al menos una: el agricultor solo verá estas.'}
      </p>
      {farms.length > 0 && (
        <ul className="farm-picker__list">
          {farms.map((farm) => (
            <li key={farm.id}>
              <label className="farm-picker__option">
                <input
                  type="checkbox"
                  checked={value.includes(farm.id)}
                  onChange={() => toggle(farm.id)}
                />
                <span>
                  <strong>{farm.name}</strong>
                  <span className="muted"> · {farm.municipality}</span>
                </span>
              </label>
            </li>
          ))}
        </ul>
      )}
    </fieldset>
  );
}
