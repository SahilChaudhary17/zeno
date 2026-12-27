export type Phase = 'dawn' | 'day' | 'dusk' | 'night'
export type Weather = 'clear' | 'cloudy' | 'rain' | 'snow'

export interface WeatherReport {
  condition: Weather
  temperature_c: number
  /** Minutes after local midnight. */
  sunrise: number
  sunset: number
}

/** Dawn and dusk sit around the real sunrise and sunset when we know them. */
export function phaseAt(minutes: number, sunrise = 6 * 60 + 30, sunset = 18 * 60 + 30): Phase {
  if (minutes >= sunrise - 45 && minutes < sunrise + 120) return 'dawn'
  if (minutes >= sunrise + 120 && minutes < sunset - 90) return 'day'
  if (minutes >= sunset - 90 && minutes < sunset + 45) return 'dusk'
  return 'night'
}
