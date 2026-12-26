const PRECOS_BR: Record<string, number> = {
  dentista: 2500,
  'clínica odontológica': 3000,
  ortodontista: 2800,
  fisioterapeuta: 1800,
  psicólogo: 2000,
  nutricionista: 1800,
  médico: 3000,
  'clínica médica': 3000,
  dermatologista: 2800,
  oftalmologista: 2500,
  pediatra: 2800,
  veterinário: 2200,
  'clínica veterinária': 2500,
  'pet shop': 1500,
  barbearia: 1200,
  'salão de beleza': 1500,
  cabeleireiro: 1400,
  manicure: 900,
  spa: 2000,
  estética: 1800,
  academia: 2000,
  crossfit: 2000,
  pilates: 1800,
  yoga: 1500,
  restaurante: 1800,
  lanchonete: 1200,
  pizzaria: 1500,
  padaria: 1300,
  cafeteria: 1200,
  hamburgueria: 1300,
  advogado: 3500,
  contador: 2800,
  imobiliária: 3000,
  arquiteto: 3000,
  escola: 2500,
  cursinho: 2000,
  construtora: 3000,
  eletricista: 1500,
  mecânica: 1800,
};
const PRECOS_US: Record<string, number> = {
  dentist: 800,
  barbershop: 500,
  restaurant: 600,
  gym: 600,
  salon: 500,
  law: 1200,
  accountant: 800,
  photographer: 600,
};

export function recommendation(niche: string, currency: string): number {
  const prices = currency === 'BRL' ? PRECOS_BR : PRECOS_US;
  const key = niche.toLowerCase();
  return (
    prices[key] ??
    Object.entries(prices).find(([name]) => key.includes(name) || name.includes(key))?.[1] ??
    (currency === 'BRL' ? 2000 : 700)
  );
}
