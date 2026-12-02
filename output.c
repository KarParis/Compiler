
//------------------------ Code in C ------------------------//

#include <stdio.h>
#include <stdlib.h>

typedef struct Complex{
	int real, img;
} Complex;

Complex* Complex_init(struct Complex* self) {
	if (self == NULL) {
		self = (Complex*) malloc(sizeof(Complex));
	}
	
	self->real = 0;
	self->img = 0;
	return self;
}

Complex* Complex_init_2(struct Complex* self, int real, int img) {
	if (self == NULL) {
		self = (Complex*) malloc(sizeof(Complex));
	}
	
	self->real = real;
	self->img = img;
	return self;
}

struct Complex* Complex_get_complex(struct Complex* self) {
	return self;
}

void Complex_set_complex(struct Complex* self, int real, int img) {
	self->real = real;
	self->img = img;
}

int Complex_get_real(struct Complex* self) {
	return self->real;
}

void Complex_set_real(struct Complex* self, int real) {
	self->real = real;
}

int Complex_get_img(struct Complex* self) {
	return self->img;
}

void Complex_set_img(struct Complex* self, int img) {
	self->img = img;
}

int Complex_squared_mod(struct Complex* self) {
	return self->real* self->real+ self->img* self->img;
}

void Complex_add(struct Complex* self, Complex* c1, Complex* c2) {
	self->real = c1->real+ c2->real;
	self->img = c1->img+ c2->img;
}

void Complex_print_complex(struct Complex* self) {
	printf("%d, %d\n", self->real, self->img);
}

int main(){
	struct Complex *c1, *c2, *c3;
	c1 = Complex_init_2(NULL, 1, 2);
	c2 = Complex_init_2(NULL, 3, 4);
	c3 = Complex_init(NULL);
	Complex_print_complex(c1);
	Complex_print_complex(c2);
	Complex_add(c3, c1, c2);
	Complex_print_complex(c3);
	Complex_set_real(c3, Complex_squared_mod(c1));
	Complex_set_img(c3, Complex_squared_mod(c2));
	Complex_print_complex(c3);
	
	return 0;
}