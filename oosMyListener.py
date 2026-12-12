from antlr4 import *
from oosListener import oosListener
from oosParser import oosParser

class oosMyListener(oosListener):

    def __init__(self):
        self.output = []
        self.tabs = 0

        self.current_class = None
        self.current_method = None
        self.raw_method_name = None
        self.in_constructor = False
        self.in_method = False

        self.return_type = None
        self.current_assignment = None
        self.current_prefix = None

        #counter for class constructors
        self.constructor_counter = 0

        #current class methods
        self.method_counts = {}

        self.if_cond = []
        self.while_cond = []

        self.symbol_table = {
            "classes": {}, 
            "local": {}
        }

        self.c_code = {}

        self.states_logs = []

        #current method or constructor in for symbol table
        self.current_info = None

    def add_tab(self):
        self.tabs += 1

    def remove_tab(self):
        self.tabs -= 1

    def add_output(self, text):
        self.output.append("\t" * self.tabs + text)

    def get_output(self):
        return "\n".join(self.output)


    #write state logs
    def write_states(self, text):
        self.states_logs.append(text)


#--------------- SYMBOL TABLE ---------------    
    
    def write_symbol_table(self):
        with open("symbolTable.txt", "w", encoding = "utf-8") as f:

            for class_name, info in self.symbol_table["classes"].items():
                f.write(f"\nClass: {class_name}\n")
                f.write("\tfields:\n")

                for name, var_type in info["fields"].items():
                    
                    #skip inhereted fields
                    if "." in info["field_paths"].get(name, name):
                        continue
                    elif var_type != "int":
                        var_type = f"struct {var_type}*"

                    f.write(f"\t\t{name}: {var_type}\n")

                if class_name == "main":
                    sections = [("methods", "method_info")]
                else:
                    f.write("\tparents:\n")
                    for parent in info["parents"]:
                        if len(info["parents"]) == 1:
                            super_name = "super"
                        else:
                            super_name = f"super_{parent}"
                        f.write(f"\t\t{parent}: {super_name}\n")
                    sections = [("constructors", "constructor_info"), ("methods", "method_info")]


                for title, key in sections:
                    f.write(f"\t{title}:\n")
                    for func_name, func_info in info[key].items():
                        f.write(f"\t\t{func_name}:\n")

                        for item, value in func_info.items():
                            if item == "local_variables":
                                f.write("\t\t\tlocal_variables:\n")
                                for name, var_type in value.items():
                                    f.write(f"\t\t\t\t{name}: {var_type}\n")

                            else:
                                f.write(f"\t\t\t{item}: {value}\n")


                if class_name != "main":
                    f.write("\treturn_types:\n")
                
                                    

#--------------- MY LISTENER ---------------

    #Start Rule
    def enterStartRule(self, ctx: oosParser.StartRuleContext):
        self.write_states("Entering of Start Rule")
        self.add_output("\n//------------------------ Code in C ------------------------//")
        self.add_output("\n#include <stdio.h>")
        self.add_output("#include <stdlib.h>")
        self.add_output("")

    def exitStartRule(self, ctx: oosParser.StartRuleContext):
        self.write_states("Exiting Start Rule")
        with open("output.c", "w") as f:
            f.write(self.get_output())
        with open("states.txt", "w") as f:
            f.write("\n".join(self.states_logs))
        self.write_symbol_table()


    #Classes    
    def enterClasses(self, ctx: oosParser.ClassesContext):
        self.write_states("Entering Classes")

    def exitClasses(self, ctx: oosParser.ClassesContext):
        self.write_states("Exiting Classes")



    #Class def
    def enterClass_def(self, ctx: oosParser.Class_defContext):
        class_name = ctx.class_name(0).getText()
        self.current_class = class_name
        self.write_states(f"Entering Class Definition : {self.current_class}")
        self.symbol_table["classes"][class_name] = {
            "parents": [],
            "fields": {},
            "field_paths": {},
            "constructors": {},
            "methods": {},
            "method_paths": {}, 
            "method_info": {}, 
            "constructor_info": {}
        }
        
        self.add_output("typedef struct " + self.current_class + "{")
        self.add_tab()

        all_classes = ctx.class_name()
        if len(all_classes) > 1:
            cur_info = self.symbol_table["classes"][class_name]
            parents = all_classes[1:]
            for parent in parents:
                parent_name = parent.getText()
                cur_info["parents"].append(parent_name)
                if len(parents) == 1:
                    super_name = "super"
                else:
                    super_name = f"super_{parent_name}"

                self.add_output(f"struct {parent_name} {super_name};")
                
              
                #get parent info
                if parent_name in self.symbol_table["classes"]:
                    parent_fields = self.symbol_table["classes"][parent_name]["fields"]
                    parent_field_paths = self.symbol_table["classes"][parent_name]["field_paths"]
                    parent_methods = self.symbol_table["classes"][parent_name]["methods"]
                    parent_method_paths = self.symbol_table["classes"][parent_name]["method_paths"]
                else:
                    parent_fields = {}
                    parent_field_paths = {}
                    parent_methods = {}
                    parent_method_paths = {}


                for field_name, field_type in parent_fields.items():
                    if field_name not in cur_info["fields"]:
                        cur_info["fields"][field_name] = field_type
                        cur_info["field_paths"][field_name] = f"{super_name}.{parent_field_paths[field_name]}"
                        
                        

                for method_name, owner_class in parent_methods.items():
                    if method_name not in cur_info["methods"]:
                        cur_info["methods"][method_name] = owner_class
                        prev_path = parent_method_paths[method_name]
                        if prev_path:
                            cur_info["method_paths"][method_name] = f"{super_name}.{prev_path}"
                        else:
                            cur_info["method_paths"][method_name] = super_name


    def exitClass_def(self, ctx: oosParser.Class_defContext):
        self.write_states(f"Exiting Class Definition : {self.current_class}\n")
        self.current_class = None



    #Class main def
    def enterClass_main_def(self, ctx: oosParser.Class_main_defContext):
        self.current_class = "main"
        self.symbol_table["classes"]["main"] = {
            "parents": {},
            "fields": {},
            "field_paths": {},
            "constructors": {},
            "methods": {},
            "method_paths": {},
            "method_info": {},
            "constructor_info": {}
        }

        self.write_states(f"Entering Main Class Definition : {self.current_class}")
        self.add_output("int main(){")
        self.add_tab()

    def exitClass_main_def(self, ctx: oosParser.Class_main_defContext):
        self.write_states(f"Exiting Main Class Definition : {self.current_class}\n")
        self.add_output("")
        self.add_output("return 0;")
        self.remove_tab()
        self.add_output("}")
        self.current_class = None



    #Class name 
    def enterClass_name(self, ctx: oosParser.Class_nameContext):
        self.write_states("Entering Class Name")

    def exitClass_name(self, ctx: oosParser.Class_nameContext):
        self.write_states("Exiting Class Name")



    #Declarations
    def enterDeclarations(self, ctx: oosParser.DeclarationsContext):
        self.write_states("Entering Declarations")

    def exitDeclarations(self, ctx: oosParser.DeclarationsContext):
        self.write_states("Exiting Declarations")



    #Class Body
    def enterClass_body(self, ctx: oosParser.Class_bodyContext):
        self.write_states("Entering Class Body")
        self.remove_tab()
        self.output.append(f"}} {self.current_class};")
        self.add_output("")
        self.constructor_counter = 0
        self.method_counts = {}

    def exitClass_body(self, ctx: oosParser.Class_bodyContext):
        self.write_states("Exiting Class Body")



    #Main Body
    def enterMain_body(self, ctx: oosParser.Main_bodyContext):
        self.write_states("Entering Main Body")

    def exitMain_body(self, ctx: oosParser.Main_bodyContext):
        self.write_states("Exiting Main Body")



    #Decl_line
    def enterDecl_line(self, ctx:oosParser.Decl_lineContext):
        self.write_states("Entering Decl_line")
        raw_var_type = ctx.types().getText()
        var_type = raw_var_type
        add_star = False

        #not int type
        if var_type != "int":
            var_type = f"struct {var_type}*"
            add_star = True

        ids = []
        for id in ctx.ID():
            var_name = id.getText()
            #local variable
            if self.in_method or self.current_class == "main":
                self.symbol_table["local"][var_name] = raw_var_type

                #add fields for main class to symbol table file 
                if self.current_class == "main" and self.current_method != "main":
                    self.symbol_table["classes"][self.current_class]["fields"][var_name] = raw_var_type
                #add fields for main method to symbol table file 
                else:
                    self.current_info["local_variables"][var_name] = var_type

                ids.append(var_name)

            #class field
            else:
                if var_name not in self.symbol_table["classes"][self.current_class]["fields"]:
                    self.symbol_table["classes"][self.current_class]["fields"][var_name] = raw_var_type
                    self.symbol_table["classes"][self.current_class]["field_paths"][var_name] = var_name
                    ids.append(var_name)

        if len(ids) == 0:
            return

        #multiple pointers at the same line
        if len(ids) > 1 and add_star:
            types_str = var_type.replace("*" , "")
            pointers = []
            for name in ids:
                pointers.append(f"*{name}")
            names_str = ", ".join(pointers)
            decl_str = f"{types_str} {names_str};"

        #multiple variables at the same line
        elif len(ids) > 1:
            names_str = ", ".join(ids)
            decl_str = f"{var_type} {names_str};"
        else:
            decl_str = f"{var_type} {ids[0]};"


        if self.in_method or self.in_constructor:
            self.add_output(decl_str)
        elif self.current_class is not None:
            self.add_output(decl_str)
            
        
                  
    def exitDecl_line(self, ctx: oosParser.Decl_lineContext):
        self.write_states("Exiting Decl_line")
        #self.add_output("")



    #Constructor Def
    def enterConstructor_def(self, ctx: oosParser.Constructor_defContext):
        self.write_states("Entering Constructor Definition")
        self.in_constructor = True
        self.in_method = True

        #clear local variables
        self.symbol_table["local"].clear()

        if ctx.class_name():
            class_name = ctx.class_name().ID().getText()
            self.constructor_counter += 1
            if self.constructor_counter == 1:
                constructor_name = f"{class_name}_init"
            else:
                constructor_name = f"{class_name}_init_{self.constructor_counter}"
                
            self.current_method = constructor_name

            #constructor info for symbol table file
            self.current_info = {
                "return_type": self.current_class,
                "param_count": len(ctx.parameters().parlist().ID()),
                "local_variables": {},
                "is_constructor": True
            }
            self.symbol_table["classes"][self.current_class]["constructor_info"][self.current_method] = self.current_info

        else:
           print("Class does not have a construtor")
           exit(0) 

        
    def exitConstructor_def(self, ctx: oosParser.Constructor_defContext):
        self.write_states("Exiting Constructor Definition")
        self.add_output("return self;")
        self.remove_tab()
        self.add_output("}")
        self.add_output("")
        self.in_constructor = False
        self.in_method = False



    #Method def
    def enterMethod_def(self, ctx: oosParser.Method_defContext):
        self.write_states("Entering Method Definition")
        self.in_method = True

        #clear local varibles
        self.symbol_table["local"].clear()

        method_name = ctx.ID().getText()
        self.raw_method_name = method_name
        
        #add method counter 0
        if method_name not in self.method_counts:
            self.method_counts[method_name] = 1
        else:
            self.method_counts[method_name] += 1

        #if a method name appears more than once, change name
        if self.method_counts[method_name] == 1:
            self.current_method = f"{self.current_class}_{method_name}"
        else:
            self.current_method = f"{self.current_class}_{method_name}_{self.method_counts[method_name]}"
            

        if ctx.class_name():
            self.return_type = f"struct {ctx.class_name().getText()}*"
        else:
            child_text = ctx.getChild(4).getText()
            if child_text == "int":
                self.return_type = "int"
            else:
                self.return_type = "void"


        #method info for symbol table file
        self.current_info = {
            "return_type": self.return_type,
            "param_count": len(ctx.parameters().parlist().ID()),
            "local_variables": {},
            "original_name": method_name,
            "c_name": self.current_method
        }
        self.symbol_table["classes"][self.current_class]["method_info"][self.current_method] = self.current_info

    def exitMethod_def(self, ctx: oosParser.Method_defContext):
        self.write_states("Exiting Method Definition")
        self.remove_tab()
        self.add_output("}")
        self.add_output("")
        self.current_method = None
        self.in_method = False
        self.raw_method_name = None



    #Method Main Def
    def enterMethod_main_def(self, ctx: oosParser.Method_main_defContext):
        self.write_states("Entering Method Main Definition")
        self.in_method = True
        self.current_method = "main"

        self.current_info = {
            "return_type": "void",
            "param_count": 0,
            "local_variables": {},
            "original_name": "main",
            "c_name": "main"
        }
        self.symbol_table["classes"]["main"]["method_info"]["main"] = self.current_info

        #clear local variables
       # self.symbol_table["local"].clear()
        
    def exitMethod_main_def(self, ctx: oosParser.Method_main_defContext):
        self.write_states("Exiting Method Main Definition")
        self.current_method = None
        self.in_method = False



    #Types
    def enterTypes(self, ctx: oosParser.TypesContext):
        self.write_states("Entering Types")

    def exitTypes(self, ctx: oosParser.TypesContext):
        self.write_states("Exiting Types")



    #Parameters
    def enterParameters(self, ctx: oosParser.ParametersContext):
        self.write_states("Entering Parameters")

    def exitParameters(self, ctx: oosParser.ParametersContext):
        self.write_states("Exiting Parameters")



    #Method Body
    def enterMethod_body(self, ctx: oosParser.Method_bodyContext):
        self.write_states("Entering Method Body")

    def exitMethod_body(self, ctx: oosParser.Method_bodyContext):
        self.write_states("Exiting Method Body")



    #Return Type
    def enterReturn_type(self, ctx: oosParser.Return_typeContext):
        self.write_states("Entering Return Type")

    def exitReturn_type(self, ctx: oosParser.Return_typeContext):
        self.write_states("Exiting Return Type")



    #Parlist
    def enterParlist(self, ctx: oosParser.ParlistContext):
        self.write_states("Entering Parlist")
        parameters = [f"struct {self.current_class}* self"]
        ids = ctx.ID()
        types = ctx.types()

        if ids and types:
            for i in range(len(ids)):
                param_type = types[i].getText()
                param_name = ids[i].getText()
                self.symbol_table["local"][param_name] = param_type

                if param_type != "int":
                    parameters.append(f"{param_type}* {param_name}")
                else:
                    parameters.append(f"{param_type} {param_name}")
        params = ", ".join(parameters)

        if ids:
            num_args = len(ids)
        else:
            num_args = 0

        if self.in_constructor:
            self.add_output(f"{self.current_class}* {self.current_method}({params}) {{")
            self.add_tab()
            self.add_output("if (self == NULL) {")
            self.add_tab()
            self.add_output(f"self = ({self.current_class}*) malloc(sizeof({self.current_class}));")
            self.remove_tab()
            self.add_output("}")
            self.add_output("")
            self.symbol_table["classes"][self.current_class]["constructors"][num_args] = self.current_method
        elif self.in_method:
            self.symbol_table["classes"][self.current_class]["methods"][(self.raw_method_name, num_args)] = self.current_method
            self.symbol_table["classes"][self.current_class]["method_paths"][(self.raw_method_name, num_args)] = ""
            self.add_output(f"{self.return_type} {self.current_method}({params}) {{")
            self.add_tab()

    def exitParlist(self, ctx: oosParser.ParlistContext):
        self.write_states("Exiting Parlist")



    #Statements
    def enterStatements(self, ctx: oosParser.StatementsContext):
        self.write_states("Entering Statements")

    def exitStatements(self, ctx: oosParser.StatementsContext):
        self.write_states("Exiting Statements")



    #Statement
    def enterStatement(self, ctx: oosParser.StatementContext):
        self.write_states("Entering Statement")

    def exitStatement(self, ctx: oosParser.StatementContext):
        self.write_states("Exiting Statement")



    #Assignment Statement
    def enterAssignment_stat(self, ctx: oosParser.Assignment_statContext):
        self.write_states("Entering Assignment Statement")
        if ctx.ID():
            name = ctx.ID().getText()
            if ctx.getChild(0).getText() == "self.":
                field_path = self.symbol_table["classes"][self.current_class]["field_paths"].get(name, name)
                self.current_assignment = f"self->{field_path}"
            else:
                self.current_assignment = name

    def exitAssignment_stat(self, ctx: oosParser.Assignment_statContext):
        self.write_states("Exiting Assignment Statement")
        if ctx.expression():
            expr_code = self.c_code[ctx.expression()]
            self.add_output(f"{self.current_assignment} = {expr_code};")
        self.current_assignment = None

    
    #Direct Call Statement
    def enterDirect_call_stat(self, ctx: oosParser.Direct_call_statContext):
        self.write_states("Entering Direct Call Statement")
                       
    def exitDirect_call_stat(self, ctx: oosParser.Direct_call_statContext):
        self.write_states("Exiting Direct Call Statement")

        func_name = ctx.func_call().ID().getText()
        arg_code = []
        arglist = ctx.func_call().arguments().arglist()
        if arglist and arglist.argitem():
            for item in arglist.argitem():
                arg_code.append(self.c_code[item.expression()])

        if ctx.ID():
            obj_name = ctx.ID().getText()

            #self.obj().function()
            if ctx.getChild(0).getText() == "self.":
                field_path = self.symbol_table["classes"][self.current_class]["field_paths"].get(obj_name, obj_name)
                obj_c = f"self->{field_path}"
                obj_class = self.symbol_table["classes"][self.current_class]["fields"][obj_name]
            
            #obj().function
            else:
                obj_c = obj_name
                obj_class = self.symbol_table["local"][obj_name]

        #self.function()
        else:
            obj_c = "self"
            obj_class = self.current_class

       
        key = (func_name, len(arg_code))
        c_func = self.symbol_table["classes"][obj_class]["methods"].get(key, f"{obj_class}_{func_name}")
        method_path = self.symbol_table["classes"][obj_class]["method_paths"].get(key, "")
        if method_path:
            obj_c = f"&{obj_c}->{method_path}"

        all_args = ", ".join([obj_c] + arg_code)
        self.add_output(f"{c_func}({all_args});")


    #If Statement
    def enterIf_stat(self, ctx: oosParser.If_statContext):
        self.write_states("Entering If Statement")
        self.if_cond.append(ctx.condition())
        
    def exitIf_stat(self, ctx: oosParser.If_statContext):
        self.write_states("Exiting If Statement")
        self.remove_tab()
        self.add_output("}")


    #Else Part
    def enterElse_part(self, ctx: oosParser.Else_partContext):
        self.write_states("Entering Else Part")
        if ctx.getChildCount() > 0:
            self.remove_tab()
            self.add_output("} else {")
            self.add_tab()

    def exitElse_part(self, ctx: oosParser.Else_partContext):
        self.write_states("Exiting Else Part")
    


    #While Statement
    def enterWhile_stat(self, ctx: oosParser.While_statContext):
        self.write_states("Entering While Statement")
        self.while_cond.append(ctx.condition())

    def exitWhile_stat(self , ctx: oosParser.While_statContext):
        self.write_states("Exiting While Statement")
        self.remove_tab()
        self.add_output("}")


    #Return Statement
    def enterReturn_stat(self, ctx: oosParser.Return_statContext):
        self.write_states("Entering Return Statement")

    def exitReturn_stat(self, ctx: oosParser.Return_statContext):
        self.write_states("Exiting Return Statement")
        if ctx.expression():
            self.add_output(f"return {self.c_code[ctx.expression()]};")
        elif ctx.ID():
            var_name = ctx.ID().getText()
            field_path = self.symbol_table["classes"][self.current_class]["field_paths"].get(var_name, var_name)
            self.add_output(f"return self->{field_path};")
        else:
            self.add_output("return self;")
        
        
    #Input Statement
    def enterInput_stat(self, ctx: oosParser.Input_statContext):
        self.write_states("Entering Input Statement")

        if ctx.ID():
            var_name = ctx.ID().getText()
        else:
            var_name = ""

        if "self" in ctx.getText():
            field_path = self.symbol_table["classes"][self.current_class]["field_paths"].get(var_name, var_name)
            self.add_output(f"scanf(\"%d\", &self -> {field_path});")
        else:
            self.add_output(f"scanf(\"%d\", &{var_name});")

    def exitInput_stat(self, ctx: oosParser.Input_statContext):
        self.write_states("Exiting Input Statement")


    #Print Statement
    def enterPrint_stat(self, ctx: oosParser.Print_statContext):
        self.write_states("Entering Print Statement")

    def exitPrint_stat(self, ctx: oosParser.Print_statContext):
        self.write_states("Exiting Print Statement")
        num_of_expr = len(ctx.expression())
        text = ", ".join(["%d"] * num_of_expr)

        args_list =[]
        for exp in ctx.expression():
            args_list.append(self.c_code[exp])
        args = ", ".join(args_list)
        self.add_output(f'printf("{text}\\n", {args});')

    #Expression 
    def enterExpression(self, ctx: oosParser.ExpressionContext):
        self.write_states("Entering Expression")

    def exitExpression(self, ctx: oosParser.ExpressionContext):
        self.write_states("Exiting Expression")
        res = ""
        if ctx.optional_sign() and ctx.optional_sign().getText():
            res += ctx.optional_sign().getText()

        terms = ctx.term()
        add_opers = ctx.add_oper()
        res += self.c_code[terms[0]]
        for i in range(1, len(terms)):
            res += f"{add_opers[i-1].getText()} {self.c_code[terms[i]]}"

        self.c_code[ctx] = res

    #Arguments
    def enterArguments(self, ctc: oosParser.ArgumentsContext):
        self.write_states("Entering Arguments")

    def exitArguments(self, ctx: oosParser.ArgumentsContext):
        self.write_states("Exiting Arguments")

    #Condition
    def enterCondition(self, ctx: oosParser.ConditionContext):
        self.write_states("Entering Condition")

    def exitCondition(self, ctx: oosParser.ConditionContext):
        self.write_states("Exiting Condition")

        terms = ctx.boolterm()
        res = self.c_code[terms[0]]
        for i in range(1, len(terms)):
            res += f" || {self.c_code[terms[i]]}"
        self.c_code[ctx] = res

        #if  condition
        if ctx in self.if_cond:
            self.add_output(f"if ({res}) {{")
            self.add_tab()
        
        #while condition    
        elif ctx in self.while_cond:
            self.add_output(f"while ({res}) {{")
            self.add_tab()
        

    #Optional Sign
    def enterOptional_sign(self, ctx: oosParser.Optional_signContext):
        self.write_states("Entering Optional Sign")

    def exitOptional_sign(self, ctx: oosParser.Optional_signContext):
        self.write_states("Exiting Optional Sign")

    #Term
    def enterTerm(self, ctx: oosParser.TermContext):
        self.write_states("Entering Term")

    def exitTerm(self, ctx: oosParser.TermContext):
        self.write_states("Exiting Term")
        factors = ctx.factor()
        mul_opers = ctx.mul_oper()
        res = self.c_code[factors[0]]

        for i in range(1, len(factors)):
            res += f"{mul_opers[i-1].getText()} {self.c_code[factors[i]]}"

        self.c_code[ctx] = res
        
    #Add Operator
    def enterAdd_oper(self, ctx: oosParser.Add_operContext):
        self.write_states("Entering Add Operator")
        
    def exitAdd_oper(self, ctx: oosParser.Add_operContext):
        self.write_states("Exiting Add Operator")


    #ArgList
    def enterArglist(self, ctx: oosParser.ArglistContext):
        self.write_states("Entering Arglist")

    def exitArglist(self, ctx: oosParser.ArglistContext):
        self.write_states("Exiting Arglist")

    #Boolterm
    def enterBoolterm(self, ctx: oosParser.BooltermContext):
        self.write_states("Entering Boolterm")

    def exitBoolterm(self, ctx: oosParser.BooltermContext):
        self.write_states("Exiting Boolterm")

        factors = ctx.boolfactor()
        res = self.c_code[factors[0]]
        for i in range(1, len(factors)):
            res += f" && {self.c_code[factors[i]]}"
        self.c_code[ctx] = res


    #Factor
    def enterFactor(self, ctx: oosParser.FactorContext):
        self.write_states("Entering Factor")

    def exitFactor(self, ctx: oosParser.FactorContext):
        self.write_states("Exiting Factor")

        # INTEGER
        if ctx.INTEGER():
            self.c_code[ctx] = ctx.INTEGER().getText()

        # '(' expression ')'
        elif ctx.expression():
            self.c_code[ctx] = f"({self.c_code[ctx.expression()]})"

        # func_call
        elif ctx.func_call():
            func_name = ctx.func_call().ID().getText()
            arg_code = []
            arglist = ctx.func_call().arguments().arglist()
            if arglist and arglist.argitem():
                for item in arglist.argitem():
                    arg_code.append(self.c_code[item.expression()])

            if ctx.ID():
                obj_name = ctx.ID(0).getText()

                #yparxei antikeimeno self.obj().function()
                if ctx.getChild(0).getText() == "self.":
                    field_path = self.symbol_table["classes"][self.current_class]["field_paths"].get(obj_name, obj_name)
                    obj_c = f"self->{field_path}"
                    obj_class = self.symbol_table["classes"][self.current_class]["fields"][obj_name]
                
                #antikeimeno obj().function()
                else:
                    obj_c = obj_name
                    obj_class = self.symbol_table["local"][obj_name]

                key = (func_name, len(arg_code))
                c_func = self.symbol_table["classes"][obj_class]["methods"].get(key, f"{obj_class}_{func_name}")
                method_path = self.symbol_table["classes"][obj_class]["method_paths"].get(key, "")
                if method_path:
                    obj_c = f"&{obj_c}->{method_path}"

                all_args = ", ".join([obj_c] + arg_code)
                self.c_code[ctx] = f"{c_func}({all_args})"


            # Constructor call
            elif ctx.getChild(0).getText() != "self." and func_name in self.symbol_table["classes"]:
                c_func = self.symbol_table["classes"][func_name]["constructors"].get(len(arg_code), f"{func_name}_init")
                all_args = ", ".join(["NULL"] + arg_code)
                self.c_code[ctx] = f"{c_func}({all_args})"

            # self method 
            else:
                key = (func_name, len(arg_code))

                c_func = self.symbol_table["classes"][self.current_class]["methods"].get(key, f"{self.current_class}_{func_name}")
                method_path = self.symbol_table["classes"][self.current_class]["method_paths"].get(key, "")
                if method_path:
                    first_arg = f"&self->{method_path}"
                else:
                    first_arg = "self"

                all_args = ", ".join([first_arg] + arg_code)
                self.c_code[ctx] = f"{c_func}({all_args})"
            

        # ID '.' ID
        elif len(ctx.ID()) == 2:
            obj_name = ctx.ID(0).getText()
            field_name = ctx.ID(1).getText()
            obj_class = self.symbol_table["local"].get(obj_name)

            if obj_class in self.symbol_table["classes"]:
                field_path = self.symbol_table["classes"][obj_class]["field_paths"].get(field_name, field_name)
                self.c_code[ctx] = f"{obj_name}->{field_path}"
            else:
                self.c_code[ctx] = f"{obj_name}->{field_name}"

        # ('self.')?ID
        elif len(ctx.ID()) == 1 and not ctx.func_call():
            var_name = ctx.ID(0).getText()
            if ctx.getChild(0).getText() == "self.":
                field_path = self.symbol_table["classes"][self.current_class]["field_paths"].get(var_name, var_name)
                self.c_code[ctx] = f"self->{field_path}"
            else:
                self.c_code[ctx] = var_name

    
    #Mul oper
    def enterMul_oper(self, ctx: oosParser.Mul_operContext):
        self.write_states("Entering Mul Operator")

    def exitMul_oper(self, ctx: oosParser.Mul_operContext):
        self.write_states("Exiting Mul Operator")

    #Argitem
    def enterArgitem(self, ctx: oosParser.ArgitemContext):
        self.write_states("Entering Argitem")

    def exitArgitem(self, ctx: oosParser.ArgitemContext):
        self.write_states("Exiting Argitem")

    #Boolfactor
    def enterBoolfactor(self, ctx: oosParser.BoolfactorContext):
        self.write_states("Entering Boolfactor")

    def exitBoolfactor(self, ctx: oosParser.BoolfactorContext):
        self.write_states("Exiting Boolfactor")

        #not 
        if ctx.condition():
            if ctx.getChild(0).getText() in ("not", "!"):
                self.c_code[ctx] = f"!({self.c_code[ctx.condition()]})"
            else:
                self.c_code[ctx] = f"({self.c_code[ctx.condition()]})"            

        elif hasattr(ctx, "boolfactor") and ctx.boolfactor():
            self.c_code[ctx] = f"!({self.c_code[ctx.boolfactor()]})"

        else:
            exp1 = self.c_code[ctx.expression(0)]
            exp2 = self.c_code[ctx.expression(1)]
            op = ctx.rel_oper().getText()
            self.c_code[ctx] = f"{exp1} {op} {exp2}"

    #Func_call
    def enterFunc_call(self, ctx: oosParser.Func_callContext):
        self.write_states("Entering Func Call")

    def exitFunc_call(self, ctx: oosParser.Func_callContext):
        self.write_states("Exiting Func Call")

    #Constructor call   
    def enterConstructor_call(self, ctx: oosParser.Constructor_callContext):
        self.write_states("Entering Constructor Call")

    def exitConstructor_call(self, ctx: oosParser.Constructor_callContext):
        self.write_states("Exiting Constructor Call")

    #Rel_oper
    def enterRel_oper(self, ctx: oosParser.Rel_operContext):
        self.write_states("Entering Rel_Oper")
    
    def exitRel_oper(self, ctx: oosParser.Rel_operContext):
        self.write_states("Exiting Rel_Oper")