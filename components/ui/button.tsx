import * as React from "react";
import {cva,type VariantProps} from "class-variance-authority";
import {cn} from "../../lib/utils";
const buttonVariants=cva("inline-flex items-center justify-center gap-2 whitespace-nowrap font-semibold transition-colors focus-visible:outline-2 disabled:pointer-events-none disabled:opacity-50",{
 variants:{
  variant:{default:"primary-btn",outline:"secondary-btn",ghost:"ui-ghost"},
  size:{default:"",sm:"ui-button-sm"}
 },
 defaultVariants:{variant:"default",size:"default"}
});
export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement>,VariantProps<typeof buttonVariants>{}
const Button=React.forwardRef<HTMLButtonElement,ButtonProps>(({className,variant,size,...props},ref)=>
 <button ref={ref} className={cn(buttonVariants({variant,size}),className)} {...props}/>
);
Button.displayName="Button";
export {Button,buttonVariants};

