export const communityColumns:string[];
export type CommunityRow={survey:string;state:string;district:string;village:string;households:number;individuals:number;indicator:string;value:number;population:string;year:number;source:string};
export function validateCommunity(rows:Record<string,unknown>[]):{accepted:CommunityRow[];errors:string[]};

