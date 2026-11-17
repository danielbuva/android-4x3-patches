import ghidra.app.script.GhidraScript;
import ghidra.app.decompiler.*;
import ghidra.program.model.listing.*;
import ghidra.program.model.address.*;
import java.io.*;
public class ExportMenuPrefix extends GhidraScript {
 public void run() throws Exception {
  long start=Long.decode(getScriptArgs()[1]), end=Long.decode(getScriptArgs()[2]);
  Function f=getFunctionAt(toAddr(start));
  for(Instruction i: currentProgram.getListing().getInstructions(new AddressSet(toAddr(start),toAddr(end)),true)) {
   for(Address a:i.getFlows()) if(!i.getFlowType().isCall() && (a.getOffset()>end || a.getOffset()<start)) {
    Address address=i.getAddress();clearListing(address,address.add(3)); byte[] ret={(byte)0xc0,3,0x5f,(byte)0xd6};currentProgram.getMemory().setBytes(address,ret);disassemble(address);break;
   }
  }
  clearListing(toAddr(end),toAddr(end+3));
  currentProgram.getMemory().setBytes(toAddr(end),new byte[]{(byte)0xc0,3,0x5f,(byte)0xd6});
  disassemble(toAddr(end));
  f.setBody(new AddressSet(toAddr(start),toAddr(end+3)));
  DecompInterface d=new DecompInterface();d.openProgram(currentProgram);
  DecompileResults r=d.decompileFunction(f,90,monitor);
  try(PrintWriter w=new PrintWriter(getScriptArgs()[0])) {w.println(r.decompileCompleted()?r.getDecompiledFunction().getC():r.getErrorMessage());}d.dispose();
 }
}
