package tw.waterballsa.bddworkshop.entity;

import jakarta.persistence.*;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Positive;
import jakarta.validation.constraints.Size;

/**
 * 玩家實體，代表參與 1A2B 遊戲的玩家
 */
@Entity
@Table(name = "player")
public class Player {

    /**
     * 玩家在遊戲中的角色 ID
     */
    @Id
    @Positive
    private Long id;

    /**
     * 玩家在遊戲中的角色
     * 可能值: P1 (第一個加入遊戲的玩家), P2 (第二個加入遊戲的玩家)
     */
    @Column(nullable = false)
    private String role;

    /**
     * 玩家的顯示名稱
     */
    @NotBlank
    @Size(min = 1, max = 20)
    @Column(nullable = false, length = 20)
    private String name;

    /**
     * 玩家設定的4位秘密數字
     * 每個數字不能重複
     */
    @Pattern(regexp = "^[0-9]{4}$")
    @Column(length = 4)
    private String secret;

    // Default constructor for JPA
    public Player() {
    }

    // Constructor with all fields
    public Player(Long id, String role, String name, String secret) {
        this.id = id;
        this.role = role;
        this.name = name;
        this.secret = secret;
    }

    // Getters and Setters
    public Long getId() {
        return id;
    }

    public void setId(Long id) {
        this.id = id;
    }

    public String getRole() {
        return role;
    }

    public void setRole(String role) {
        this.role = role;
    }

    public String getName() {
        return name;
    }

    public void setName(String name) {
        this.name = name;
    }

    public String getSecret() {
        return secret;
    }

    public void setSecret(String secret) {
        this.secret = secret;
    }

    @Override
    public String toString() {
        return "Player{" +
                "id=" + id +
                ", role='" + role + '\'' +
                ", name='" + name + '\'' +
                ", secret='" + secret + '\'' +
                '}';
    }
}
