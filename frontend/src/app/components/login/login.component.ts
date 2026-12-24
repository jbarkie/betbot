import {
  Component,
  EventEmitter,
  inject,
  Output,
  ChangeDetectionStrategy,
} from '@angular/core';
import {
  FormBuilder,
  FormGroup,
  ReactiveFormsModule,
  Validators,
} from '@angular/forms';
import { RouterModule } from '@angular/router';
import { AuthStore } from '../../services/auth/auth.store';
import { ToastService } from '../toast/toast.service';
import { LoginError } from '../models';

@Component({
  selector: 'app-login',
  standalone: true,
  imports: [ReactiveFormsModule, RouterModule],
  template: `
    <div class="modal-box">
      <h3 id="login-title" class="font-bold text-lg mb-2">Login</h3>
      <form [formGroup]="loginForm" (ngSubmit)="onSubmit()">
        <div class="form-control">
          <label class="label" for="login-username">
            <span class="label-text">Username</span>
          </label>
          <input
            id="login-username"
            name="username"
            type="text"
            autocomplete="username"
            autocapitalize="none"
            spellcheck="false"
            formControlName="username"
            placeholder="Username"
            class="input input-bordered w-full"
          />
          @if (isInvalid('username')) {
            <p class="text-error mt-1">Username is required.</p>
          }
        </div>
        <div class="form-control mt-2">
          <label class="label" for="login-password">
            <span class="label-text">Password</span>
          </label>
          <input
            id="login-password"
            name="password"
            type="password"
            autocomplete="current-password"
            formControlName="password"
            placeholder="Password"
            class="input input-bordered w-full mt-2"
          />
          @if (isInvalid('password')) {
            <p class="text-error mt-1">Password is required.</p>
          }
        </div>
        <div class="modal-action">
          <p>
            Need an account?
            <a (click)="onRegisterLinkClick()" routerLink="/register"
              >Register here</a
            >
          </p>
          <button
            type="submit"
            class="btn btn-primary"
            [disabled]="loginForm.invalid"
          >
            Login
          </button>
          <button
            type="button"
            class="btn"
            data-testid="cancel-login"
            (click)="closeModal.emit()"
          >
            Cancel
          </button>
        </div>
      </form>
    </div>
  `,
  // daisyUI's modal grid needs .modal-box as a direct child next to
  // .modal-backdrop, so the host element must not create its own box.
  changeDetection: ChangeDetectionStrategy.Eager,
  styles: `
    :host {
      display: contents;
    }
  `,
})
export class LoginComponent {
  loginForm: FormGroup;
  @Output() closeModal = new EventEmitter<void>();

  private formBuilder = inject(FormBuilder);
  private toastService = inject(ToastService);
  private authStore = inject(AuthStore);

  constructor() {
    this.loginForm = this.formBuilder.group({
      username: ['', Validators.required],
      password: ['', Validators.required],
    });
  }

  async onSubmit() {
    if (this.loginForm.valid) {
      try {
        await this.authStore.login({
          username: this.loginForm.get('username')?.value,
          password: this.loginForm.get('password')?.value,
        });
        if (this.authStore.isAuthenticated()) {
          this.toastService.showSuccess('Login successful');
          this.loginForm.reset();
        }
      } catch (error) {
        this.handleLoginError(error as LoginError);
      }
    }
  }

  private handleLoginError(error: LoginError) {
    console.error('Login failed', error);
    let errorMessage = 'Login failed. Please try again.';
    if (error.status === 401) {
      errorMessage = 'Invalid username or password.';
    } else if (error.status === 429) {
      errorMessage =
        'Too many failed login attempts. Please try again in a few minutes.';
    }
    this.toastService.showError(errorMessage);
    this.loginForm.reset();
  }

  isInvalid(controlName: string) {
    return (
      this.loginForm.get(controlName)?.invalid &&
      (this.loginForm.get(controlName)?.dirty ||
        this.loginForm.get(controlName)?.touched)
    );
  }

  onRegisterLinkClick() {
    this.authStore.hideLoginModal();
  }
}
