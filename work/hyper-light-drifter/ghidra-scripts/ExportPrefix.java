import ghidra.app.script.GhidraScript;
import ghidra.app.decompiler.*;
import ghidra.program.model.listing.*;
import ghidra.program.model.address.*;
import java.io.*;
public class ExportPrefix extends GhidraScript {
 public void run() throws Exception {
  String[] args=getScriptArgs(); Address start=toAddr(args[0]);Address end=toAddr(args[1]);
  Function f=getFunctionAt(start);clearListing(end,end.add(3));setBytes(end,new byte[]{(byte)0xc0,3,0x5f,(byte)0xd6});disassemble(end);
  f.setBody(new AddressSet(start,end.add(3)));
  DecompInterface d=new DecompInterface();d.openProgram(currentProgram);
  DecompileResults r=d.decompileFunction(f,120,monitor);
  try(PrintWriter w=new PrintWriter(args[2])) { if(r.decompileCompleted())w.println(r.getDecompiledFunction().getC());else w.println(r.getErrorMessage()); }
  d.dispose();
 }
}
