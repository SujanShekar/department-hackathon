export const columns:string[];
export type Aggregate={geography:string;level:string;parent:string;state?:string;indicator:string;value:number|null;population:string;year:number;source:string};
export function validateRows(rows:Record<string,unknown>[]):{accepted:Aggregate[];errors:string[]};
export function parseCSV(text:string):Record<string,unknown>[];

